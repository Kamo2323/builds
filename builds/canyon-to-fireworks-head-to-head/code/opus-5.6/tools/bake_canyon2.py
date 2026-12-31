# 1 m lidar of Glen Canyon -> height map + 3D signed distance field in film coordinates.
# film axes: -z is the flight direction (west in reality), +x is right (north), y up, river surface = 0
import numpy as np,json
from scipy import ndimage as N
A=np.concatenate([np.load('assets/dem/gA.npy'),np.load('assets/dem/gB.npy')],1)      # rows north->south, cols west->east
S=.70; V=.95                                                                          # squeeze sideways: a narrower, steeper canyon
m=np.isnan(A); i=N.distance_transform_edt(m,return_distances=False,return_indices=True); B=A[tuple(i)]
far=N.distance_transform_edt(m); r=np.random.default_rng(4)
def noise(shape,cells,seed):
    g=np.random.default_rng(seed).normal(size=(shape[0]//cells+4,shape[1]//cells+4)); z=N.zoom(g,cells,order=3); return z[:shape[0],:shape[1]]
rough=sum(noise(B.shape,c,c)*c*.05 for c in(16,48,140)); w=np.clip(far/60,0,1); B=B*(1-w)+(N.gaussian_filter(B,30)+rough)*w      # the unmapped rim becomes rolling plateau
river=np.nanpercentile(A,1.0); print('river level',river,'shape',B.shape)
H=(B-river)*V
low=H<1.2; lab,n=N.label(low); big=np.argmax(np.bincount(lab.ravel())[1:])+1; water=lab==big; d=N.distance_transform_edt(~water); din=N.distance_transform_edt(water)
H=np.where(water,-np.minimum(din*.16,6.),np.maximum(H,.05+np.minimum(d*.05,1.5)))      # a river bed
# grid: rows -> x (north positive), cols -> z (east positive)
np.save('assets/dem/H.npy',H.astype('f4')); np.save('assets/dem/water.npy',water)
from PIL import Image
gy,gx=np.gradient(H);sh=np.clip(.6-gx*.3+gy*.3,0,1);h=np.clip(H/330,0,1);im=np.stack([sh*(.3+.7*h),sh*(.4+.4*h),sh*(1-.6*h)],-1);im[water]=[.1,.25,.5]
Image.fromarray((im*255).astype('uint8')).resize((1840,1072)).save('refs/glen1.png'); print(H.max(),water.mean())
# ---- film grid: x north, z east, origin at the start of the flight
import numba as nb,time
R0,C0=1850,2750
pad=900; Hp=np.pad(H,((0,pad),(0,0)),mode='edge'); fa=np.arange(pad)[:,None]/60.
edge=N.gaussian_filter1d(H[-40:].mean(0),40); pl=np.maximum(N.gaussian_filter1d(np.where(edge<150,np.percentile(edge,70),edge),120),180.)
nz=sum(noise((pad,H.shape[1]),c,c+1)*c*.05 for c in(16,48,140)); k=np.clip(fa/4,0,1); Hp[-pad:]=Hp[-pad:]*(1-k)+(pl[None]+nz)*k
xs=lambda r:(R0-r)*S; zs=lambda c:(c-C0)*S
rr,cc=np.mgrid[0:Hp.shape[0],0:Hp.shape[1]].astype('f4'); X=(R0-rr)*S; Z=(cc-C0)*S
# the coast: the canyon ends in sea cliffs
n1=noise(Hp.shape,150,11)*42+noise(Hp.shape,48,12)*16+noise(Hp.shape,18,13)*5
coast=-1035-.10*np.abs(X-60)+n1; e=Z-coast                                                # >0 is land
fall=np.clip(e/46+.5,0,1); fall=fall*fall*(3-2*fall)
stk=np.zeros_like(Hp)
for sx,sz,r,h in[(-205,-1165,27,92),(-262,-1235,17,58),(330,-1190,33,118),(392,-1275,20,36),(250,-1330,13,15),(-420,-1300,30,84)]:
    d=np.hypot(X-sx,(Z-sz)*.8)+noise(Hp.shape,24,int(abs(sx)))*4.5; q=np.clip((r*1.25-d)/(r*.50),0,1); stk=np.maximum(stk,(q**1.35)*h*(1+.16*noise(Hp.shape,16,int(abs(sz))))+(d<r*1.25+16)*np.clip((r*1.25+16-d)/16,0,1)*5)
sea=-22.; Hf=np.where(e>40,Hp,sea+(Hp-sea)*fall); Hf=np.maximum(Hf,sea+stk*1.0+(stk>0)*18)
riv=np.interp(Z[0],[-1400,-1048,-941,-808,-675,-541,-408,-275,-141,0,140,640],[150,157,204,221,204,171,151,97,31,-9,-20,60])[None]
side=np.clip((riv-X-45)/90,0,1); low=np.interp(Z[0],[-1200,-980,-760,-520,-300,-60,200,500],[.42,.42,.62,.46,.58,.5,.66,.9])[None]+noise(Hp.shape,120,77)*.05
Hf=np.where(Hf>25,25+(Hf-25)*(1-side*(1-low)),Hf).astype('f4')
x0,x1,z0,z1,y0,y1=-704,704,-1408,640,-24,408; v=4.
nx,ny,nz_=int((x1-x0)/v),int((y1-y0)/v),int((z1-z0)/v); print('sdf',nx,ny,nz_)
gx=x0+(np.arange(nx)+.5)*v; gz=z0+(np.arange(nz_)+.5)*v; gy=y0+(np.arange(ny)+.5)*v
samp=lambda a,xx,zz:N.map_coordinates(a,[(R0-xx/S),(zz/S+C0)],order=1,mode='nearest')
XX,ZZ=np.meshgrid(gx,gz,indexing='xy'); Hc=samp(Hf,-XX,ZZ)                                # [z,x]
occ=(gy[:,None,None]<Hc[None]); t=time.time()
d=N.distance_transform_edt(~occ).astype('f4')*v-N.distance_transform_edt(occ).astype('f4')*v; print('edt',time.time()-t)
@nb.njit(parallel=True,fastmath=True)
def refine(d,Hf,gx,gy,gz,S,R0,C0):
    K=20; ny,nz,nx=d.shape
    for iz in nb.prange(nz):
        for iy in range(ny):
            for ix in range(nx):
                a=d[iy,iz,ix]
                if abs(a)>13:continue
                r=int(R0+gx[ix]/S+.5);c=int(gz[iz]/S+C0+.5);y=gy[iy];inside=y<Hf[min(max(r,0),Hf.shape[0]-1),min(max(c,0),Hf.shape[1]-1)];b=1e9
                for dr in range(-K,K+1,1):
                    q=r+dr
                    if q<0 or q>=Hf.shape[0]:continue
                    for dc in range(-K,K+1,1):
                        w=c+dc
                        if w<0 or w>=Hf.shape[1]:continue
                        h=Hf[q,w];e=(h-y) if inside else (y-h)
                        if e<0:e=0.
                        s=((q-R0)*S-gx[ix])**2+((w-C0)*S-gz[iz])**2+e*e
                        if s<b:b=s
                g=b**.5; d[iy,iz,ix]=-g if inside else g
    return d
t=time.time(); d=refine(d,Hf,gx,gy,gz,S,R0,C0); print('refine',time.time()-t)
d=d[:,:,::1]; d=N.gaussian_filter(d,.55); np.clip(d,-60,120).astype('f2').tofile('assets/canyon2_sdf.bin')                    # order y,z,x -> 3D texture (x,z,y)
json.dump(dict(min=[x0,y0,z0],max=[x1,y1,z1],dim=[nx,ny,nz_]),open('assets/canyon2.json','w'))
# fine height detail (what the 4 m field cannot hold), 1 m
X2,Z2=np.meshgrid(np.arange(x0,x1,1.)+.5,np.arange(z0,z1,1.)+.5,indexing='xy'); h1=samp(Hf,-X2,Z2); det=np.clip(h1-N.gaussian_filter(h1,4),-3,3)
(np.clip(det/6+.5,0,1)*255).astype('u1').tofile('assets/canyon2_det.bin'); print('det',det.shape,det.std())
gy_,gx_=np.gradient(h1);sh=np.clip(.6-gx_*.3+gy_*.3,0,1);h=np.clip(h1/330,0,1);im=np.stack([sh*(.3+.7*h),sh*(.4+.4*h),sh*(1-.6*h)],-1);im[h1<0]=[.1,.25,.5]
Image.fromarray((np.transpose(im,(1,0,2))[::1]*255).astype('uint8')).resize((1536,1056)).save('t2/glen2new.png')      # up = right of flight, left = forward
