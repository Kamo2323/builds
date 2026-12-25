# Recolours the scanned plants for the planet. a: rgb+alpha, b: normal xy, roughness, ao
import numpy as np, os, glob, sys
from PIL import Image
from concurrent.futures import ThreadPoolExecutor
from scipy.ndimage import gaussian_filter, distance_transform_edt
r=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'); out=os.path.join(r,'app','public','assets','flora')
R={ # dark, mid, light, how much of the original hue difference survives
 'anthurium_botany_01':([.10,.004,.02],[.62,.03,.07],[1.0,.42,.30],.0),
 'calathea_orbifolia_01':([.05,.006,.05],[.42,.03,.24],[1.0,.62,.70],.0),
 'fern_02':([.004,.05,.055],[.02,.30,.27],[.42,.86,.58],.0),
 'nettle_plant':([.09,.01,.008],[.72,.13,.06],[1.0,.62,.28],.0),
 'shrub_02':([.07,.012,.0],[.78,.30,.03],[1.0,.80,.32],.0),
 'shrub_03':([.08,.0,.03],[.66,.02,.16],[1.0,.46,.50],.0),
 'shrub_04':([.02,.03,.07],[.13,.20,.42],[.66,.74,.96],.0),
 'weed_plant_02':([.02,.04,.03],[.10,.36,.22],[.80,.90,.36],.0),
 'shrub_sorrel_01':([.03,.05,.01],[.36,.44,.05],[.95,.92,.40],.0),
 'pachira_aquatica_01:leaves':([.09,.0,.02],[.74,.03,.10],[1.0,.44,.26],.0),
 'pachira_aquatica_01:bark':([.03,.02,.035],[.22,.16,.21],[.66,.55,.56],.2),
 'periwinkle_plant':([.0,.03,.045],[.03,.24,.30],[.50,.86,.80],.0),
 'crystalline_iceplant':([.05,.0,.04],[.50,.05,.30],[1.0,.60,.76],.15),
 'cheiridopsis_succulent':([.0,.05,.07],[.08,.38,.42],[.80,.95,.80],.1),
 'moss_01':([.01,.05,.03],[.13,.34,.10],[.85,.86,.35],.0),
 'root_cluster_01':([.03,.02,.03],[.26,.18,.20],[.72,.58,.52],.25),'root_cluster_02':([.03,.02,.03],[.26,.18,.20],[.72,.58,.52],.25),'single_root':([.03,.02,.03],[.26,.18,.20],[.72,.58,.52],.25),
 'dead_tree_trunk_02':([.03,.02,.03],[.26,.18,.20],[.72,.58,.52],.25),'lambis_shell':None}
rock=([.045,.045,.065],[.27,.25,.28],[.78,.70,.66],.22)
for k in('boulder_01','namaqualand_boulder_02','namaqualand_boulder_05','rock_moss_set_01','rock_moss_set_02','namaqualand_cliff_01','namaqualand_cliff_02','rock_face_01','rock_face_02'): R[k]=rock
S=1024
def load(p,mode='RGB'): return np.asarray(Image.open(p).convert(mode).resize((S,S),Image.LANCZOS),np.float32)/255
def one(k):
    i,part=(k.split(':')+[''])[:2]; d=os.path.join(r,'dl','ph',i,'textures'); f=lambda s:[p for p in glob.glob(os.path.join(d,f'*{part}*{s}*')) ]
    a=load(f('_diff_')[0]); n=load(f('_nor_gl_')[0]); m=load(f('_arm_')[0]) if f('_arm_') else np.dstack([load(f('_ao_')[0],'L') if f('_ao_') else np.ones((S,S),np.float32),load((f('_rough_') or f('_roughness_'))[0],'L') if (f('_rough_') or f('_roughness_')) else np.full((S,S),.6,np.float32),np.zeros((S,S),np.float32)]); al=[p for p in glob.glob(os.path.join(d,'*')) if os.path.basename(p).lower() in('alpha.png','opacity.png','leaves_alpha.png')]
    A=load(al[0],'L') if al and part!='bark' else np.ones((S,S),np.float32)
    lin=a**2.2; l=(lin*[.25,.65,.1]).sum(-1)**(1/2.2); inside=A>.5; lo,hi=np.percentile(l[inside],[2,98.5]); t=np.clip((l-lo)/(hi-lo),0,1)
    if R[k]:
        D,Mi,Hi,keep=[np.array(x,np.float32) if not np.isscalar(x) else x for x in R[k]]; t3=t[...,None]
        c=np.where(t3<.5,D+(Mi-D)*(t3*2),Mi+(Hi-Mi)*(t3*2-1)) # ramps are written in linear light
        chroma=lin/(l[...,None]**2.2+1e-3); c=c*(1-keep)+keep*c*np.clip(chroma,.3,2.5); c=np.clip(c,0,1)**(1/2.2)
        if 'rock' in k or 'boulder' in k or 'cliff' in k: # keep moss green-gold where the scan was green
            g=np.clip((a[...,1]-np.maximum(a[...,0],a[...,2]))*9,0,1)[...,None]; c=c*(1-g)+g*(np.array([.36,.42,.12])*(.35+1.3*t3))
    else: c=a
    if (A<.5).any(): # bleed colour past the leaf edge
        idx=distance_transform_edt(A<.6,return_distances=False,return_indices=True); c=c[idx[0],idx[1]]
        A=np.clip((A-.5)*1.3+.5,0,1)
    n2=k.replace(':','_'); q=lambda x:(np.clip(x,0,1)*255).round().astype(np.uint8)
    Image.fromarray(q(np.dstack([c,A])),'RGBA').save(os.path.join(out,n2+'_a.png')); Image.fromarray(q(np.dstack([n[...,0],n[...,1],m[...,1],np.maximum(m[...,0],.02)])),'RGBA').save(os.path.join(out,n2+'_b.png'))
    return n2,Image.fromarray(q(c*A[...,None]+(1-A[...,None])*.12)).resize((256,256))
os.makedirs(out,exist_ok=True)
with ThreadPoolExecutor(3) as ex: res=list(ex.map(one,R))
im=Image.new('RGB',(256*8,256*((len(res)+7)//8)))
for j,(n,x) in enumerate(res): im.paste(x,((j%8)*256,(j//8)*256))
im.save(os.path.join(r,'temp','plants_tex.jpg')); print(len(res),[n for n,_ in res])
