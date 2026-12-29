"""Prepares every file in assets_windows from the CC0 downloads in downloads/windows. python make_assets.py [leaves tree dome maps]"""
import sys,json,numpy as np,cv2,os
from pathlib import Path
cv2.setNumThreads(1); R=Path('downloads/windows'); A=Path('assets_windows'); A.mkdir(exist_ok=True); todo=sys.argv[1:] or ['leaves','tree','dome','maps']
def outlines(name,eps,grow):
    o=cv2.imread(str(R/f'acg/{name}_Opacity.jpg'),0); m=(o>128).astype(np.uint8); H,W=m.shape; k=max(3,W//90)|1
    m=cv2.morphologyEx(m,cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(k,k))); m=cv2.erode(m,np.ones((3,3),np.uint8))
    out=[]; dbg=cv2.imread(str(R/f'acg/{name}_Color.jpg'))
    for c in cv2.findContours(m,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)[0]:
        if cv2.contourArea(c)<W*H*.004: continue
        p=cv2.approxPolyDP(c,eps*cv2.arcLength(c,True),True)[:,0].astype(float); cv2.polylines(dbg,[p.astype(np.int32)],True,(255,0,255),2)
        if (np.roll(p,-1,0)[:,1]*p[:,0]-np.roll(p,-1,0)[:,0]*p[:,1]).sum()>0: p=p[::-1]   # counterclockwise once the y axis points up
        q=p.copy(); q[:,1]=-q[:,1]; c0=(q.max(0)+q.min(0))/2; s=np.ptp(q,0).max(); q=(q-c0)/s
        k=np.zeros_like(m); cv2.drawContours(k,[c],-1,1,-1); rgb=((cv2.imread(str(R/f'acg/{name}_Color.jpg'))[k>0]/255.)**2.2).mean(0)[::-1]
        out.append(dict(colour=rgb.round(3).tolist(),shape=q.round(4).tolist(),uv=np.stack((p[:,0]/W,1-p[:,1]/H),1).round(5).tolist()))
    print(name,len(out),'leaves',[q['colour'] for q in out]); return out,dbg
if 'leaves' in todo:
    got={}; shots=[]
    for key,name,eps in (('maple','LeafSet028',.012),('ivy','LeafSet017',.014),('elm','LeafSet007',.012)):
        got[key],dbg=outlines(name,eps,0); shots.append(cv2.resize(dbg,(600,int(600*dbg.shape[0]/dbg.shape[1]))))
        im=cv2.imread(str(R/f'acg/{name}_Color.jpg')); cv2.imwrite(str(A/(key+'.jpg')),im,[1,92])
    (A/'leaves.json').write_text(json.dumps(got)); h=max(s.shape[0] for s in shots); cv2.imwrite('work/windows/outl.jpg',cv2.hconcat([cv2.copyMakeBorder(s,0,h-s.shape[0],0,0,0) for s in shots]),[1,88])
if 'tree' in todo:
    exec(open('prep/windows/make_tree.py').read().split("v,uv,f=load('trunk')")[0])
    z=np.load('work/windows/jac_tmp.npz'); keep=z['size']>1.5; f=z['wf'][keep[z['lab'][z['wf'][:,0]]]]; used,inv=np.unique(f,return_inverse=True); lv,lf,_=weld(z['wv'][used],inv.reshape(-1,3),.045)
    v,_,_=load('leaves'); q=v[::7]; cell,back,n=np.unique(np.floor(q/.72).astype(int),axis=0,return_inverse=True,return_counts=True); c=np.stack([np.bincount(back.ravel(),q[:,i]) for i in range(3)],1)/n[:,None]; ok=n>24
    np.savez_compressed(A/'tree.npz',trunk_v=z['tv'].astype(np.float16).astype(np.float32),trunk_f=z['tf'],trunk_uv=z['tuv'].astype(np.float32),limb_v=lv.astype(np.float32),limb_f=lf.astype(np.int32),leaf_p=c[ok].astype(np.float32),leaf_n=np.minimum(n[ok],400).astype(np.int32))
    print('limbs',len(lv),len(lf),'sprays',ok.sum())
    im=cv2.imread(str(R/'jacaranda_tree/textures/jacaranda_tree_trunk_diff_1k.jpg')); cv2.imwrite(str(A/'bark.jpg'),im,[1,90])
if 'dome' in todo:
    import OpenEXR
    x=cv2.imread(str(R/'autumn_park_4k.hdr'),cv2.IMREAD_UNCHANGED)[:,:,::-1]; h=x.shape[0]; top,low=52,-5; b=x[round(h*(90-top)/180):round(h*(90-low)/180)]; b=np.minimum(b,14.).astype(np.float16)
    with OpenEXR.File({'compression':OpenEXR.ZIP_COMPRESSION,'type':OpenEXR.scanlineimage},{'RGB':np.ascontiguousarray(b)}) as e: e.write(str(A/'trees_and_sky.exr'))
    print('dome',b.shape,(A/'trees_and_sky.exr').stat().st_size>>10,'KB')
if 'maps' in todo:
    for out,src,q in (('stone.jpg','worn_rock_natural_01_Diffuse_4k.jpg',90),('stone_h.jpg','worn_rock_natural_01_Displacement_4k.jpg',90),('ashlar.jpg','sandstone_blocks_08_Diffuse_2k.jpg',92),('ashlar_h.jpg','sandstone_blocks_08_Displacement_2k.jpg',92),('worn.jpg','sandstone_blocks_04_Diffuse_2k.jpg',92),('worn_h.jpg','sandstone_blocks_04_Displacement_2k.jpg',92),
                      ('rubble.jpg','old_stone_wall_Diffuse_2k.jpg',90),('rubble_h.jpg','old_stone_wall_Displacement_2k.jpg',90),('slate.jpg','roof_slates_02_Diffuse_2k.jpg',90),('slate_h.jpg','roof_slates_02_Displacement_2k.jpg',90),('path.jpg','grass_path_3_Diffuse_2k.jpg',90)):
        im=cv2.imread(str(R/src),0 if out.endswith('_h.jpg') else 1); cv2.imwrite(str(A/out),im,[1,q]); lin=((im/255.)**2.2).reshape(-1,im.shape[2] if im.ndim==3 else 1).mean(0)[::-1]; print(out,im.shape,'mean linear',lin.round(3))
    im=cv2.imread(str(R/'acg/SurfaceImperfections007_Color.jpg'),0); im2=cv2.imread(str(R/'acg/SurfaceImperfections013_Color.jpg'),0); cv2.imwrite(str(A/'specks.jpg'),np.maximum(im,(im2*.8).astype(np.uint8)),[1,90])
print('total',sum(f.stat().st_size for f in A.iterdir())>>20,'MB')
