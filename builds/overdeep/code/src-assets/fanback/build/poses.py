# writes ../poses.json: test poses as bone-local rotation deltas (x,y,z,w). pose = rest * delta, same as three.js bone.quaternion = rest * delta
import json,numpy as np; from scipy.spatial.transform import Rotation as Q; from scipy.optimize import least_squares; from fb import TMP
J=json.load(open(TMP+'/bones.json')); D=np.pi/180; H={k:np.array(v[0]) for k,v in J.items()}; T={k:np.array(v[1]) for k,v in J.items()}; PAR={k:v[2] for k,v in J.items()}
def rest(k): y=T[k]-H[k]; y/=np.linalg.norm(y); x=np.array(J[k][3]); x=x-y*(x@y); x/=np.linalg.norm(x); return np.stack([x,y,np.cross(x,y)],1)
R0={k:rest(k) for k in J}; ORDER=[]
def add(k):
    if k in ORDER: return
    if PAR[k]: add(PAR[k])
    ORDER.append(k)
[add(k) for k in J]
def fk(p,only=None):
    W={}; O={}; off=np.array(p.get('_',(0,0,0)),float)
    for k in (only or ORDER):
        q=PAR[k]; d=Q.from_quat(p[k]).as_matrix() if k in p else np.eye(3)
        if q is None: W[k]=R0[k]@d; O[k]=H[k]
        else: S=W[q]@R0[q].T; W[k]=S@R0[k]@d; O[k]=O[q]+S@(H[k]-H[q])+(off if k=='pelvis' else 0)
    return W,O
def e(x=0,y=0,z=0): return Q.from_euler('xyz',[x*D,y*D,z*D]).as_quat().tolist()   # degrees about the local axes
LEN={k:np.linalg.norm(T[k]-H[k]) for k in J}
def reach(p,n,target,toe=(0,0,0),guess=None,lift=0,wt=1.):
    """leg IK: puts the toe joint of leg n at target. toe is the toe direction change in degrees (pitch). small angles are preferred"""
    ks=[f'{n}_{q}' for q in ('hip','upper','lower','foot','toe')]; ch=[]; k=ks[-1]
    while k: ch.insert(0,k); k=PAR[k]
    d0=Q.from_euler('x',toe[0]*D).apply(T[ks[4]]-H[ks[4]])/LEN[ks[4]]; g=np.zeros(8) if guess is None else np.array(guess,float)
    def put(a): q=dict(p); q[ks[0]]=e(a[0],0,a[1]); q[ks[1]]=e(a[2],a[3],a[4]); q[ks[2]]=e(a[5]); q[ks[3]]=e(a[6]); q[ks[4]]=e(a[7]); return q
    w=np.array([1.6,2.,1,1.6,1.6,.8,1,.8])*.0010
    def res(a): W,O=fk(put(a),ch); return np.r_[(O[ks[4]]-target)*30*wt,(W[ks[4]][:,1]-d0)*2,(a-g)*w]
    s=least_squares(res,g,x_scale=30.,bounds=(-np.array([45,30,80,40,40,75,70,70.]),np.array([45,30,80,40,40,75,70,70.]))) if guess is None else least_squares(res,np.clip(g,-39,39),x_scale=30.)
    W,O=fk(put(s.x),ch); print(f'  {n} miss {np.linalg.norm(O[ks[4]]-target)*1e3:.0f} mm  angles',np.round(s.x).astype(int)); p.update({k:v for k,v in put(s.x).items() if k in ks}); return p
CR=[k for k in J if k.startswith('crest')]; TF=[k for k in J if k.startswith('tailfan')]; LEGS=('LF','LM','LB','RF','RM','RB'); TOE={n:H[f'{n}_toe'] for n in LEGS}
TILT={k:np.degrees(np.arctan2(T[k][2]-H[k][2],T[k][1]-H[k][1])) for k in CR}
def crest(p,a):    # a 1 = bind spread, 0 = folded flat along the back
    for k in CR: p[k]=e(-(80+TILT[k])*(1-a))
def pecs(p,a,sweep=0):   # rays gather toward ray 9 and sweep back along the flank
    for s in 'LR':
        for i in range(1,10):
            k=f'pec_{s}_{i}'; y0=R0[k][:,1]; ax=R0[k][:,0]; ref=R0[f'pec_{s}_7'][:,1]; an=np.degrees(np.arctan2(np.cross(y0,ref)@ax,y0@ref)); sg=1 if s=='L' else -1; q=e((an*.86)*(1-a)); f=Q.from_quat(q)
            out=R0[k].T@np.array([0,1.,0]); p[k]=(Q.from_rotvec(out*D*sg*(30*(1-a)+sweep))*f).as_quat().tolist()
def tfan(p,a):
    n=len(TF); 
    for i,k in enumerate(TF): an=np.degrees(np.arctan2(T[k][1]-H[k][1],-(T[k][2]-H[k][2]))); p[k]=e(an*(1-a)*.85)
def axial(p,ks,x=0,z=0,y=0): 
    for k in ks: p[k]=e(x/len(ks),y/len(ks),z/len(ks))
SP=['spine_1','spine_2','spine_3','spine_4']; NK=['neck_1','neck_2','head']; TL=[f'tail_{i}' for i in range(1,7)]
P={'rest':{}}
if __name__=='__main__':
    p=P['closed']={'jaw':e(-17)}
    p=P['leglift']={'_':[-.03,0,0],'jaw':e(-14)}; reach(p,'LF',TOE['LF']+[.03,.42,.26],toe=(55,0,0)); p['LF_hook']=e(-20)
    for n in ('LM','LB','RF','RM','RB'): reach(p,n,TOE[n])
    p=P['jaw']={'jaw':e(38),'head':e(-16),'neck_2':e(-8)}
    p=P['neck50']={}; axial(p,NK,z=50); p['jaw']=e(-6)
    p=P['neck50r']={}; axial(p,NK,z=-50,x=16); p['jaw']=e(-17)
    p=P['fold']={'jaw':e(-17)}; crest(p,0); pecs(p,0); tfan(p,0)
    # hiding: belly on the ground, head and tail curled in at the sides, every fin spread wide
    p=P['plant']={'_':[0,-.70,-.02],'jaw':e(-17),'pelvis':e(-6)}; axial(p,SP,x=8); axial(p,NK,x=46,z=104); axial(p,TL,x=-34,z=-190); pecs(p,1.10,-26); tfan(p,1)
    for i,k in enumerate(CR): p[k]=e(np.interp(i,[0,13],[34,-24]))
    for n in LEGS: reach(p,n,TOE[n]*[1.08,1,1]+[0,0,-.02 if n[1]=='B' else .04 if n[1]=='F' else 0])
    p=P['leap']={'_':[0,.62,.25],'pelvis':e(-14),'jaw':e(24)}; axial(p,SP,x=-14); axial(p,NK,x=-4); axial(p,TL,x=-26,z=18); crest(p,.55); pecs(p,.8,8)
    for n,q,t in (('LF',(.0,1.05,.80),-60),('RF',(.05,.90,.70),-50),('LM',(.10,.80,-.22),50),('RM',(-.06,.86,-.14),50),('LB',(-.02,.66,-.52),70),('RB',(.02,.74,-.42),70)): reach(p,n,TOE[n]+q,toe=(t,0,0),wt=.6)
    for s in 'LR': p[f'{s}F_hook']=e(-50)
    p=P['stride']={'_':[0,-.03,0],'jaw':e(-12)}; axial(p,SP,z=10); axial(p,NK,z=-12,x=4); axial(p,TL,z=-34,x=-6); crest(p,.8)
    for n,q,t in (('LF',(0,.0,.22),0),('RM',(0,0,.16),0),('LB',(0,0,.20),0),('RF',(0,.0,-.24),0),('LM',(0,.10,-.05),30),('RB',(0,.09,-.05),30)): reach(p,n,TOE[n]+q,toe=(t,0,0))
    json.dump({k:{a:[round(float(c),5) for c in b] for a,b in v.items()} for k,v in P.items()},open('../poses.json','w')); print({k:len(v) for k,v in P.items()})
