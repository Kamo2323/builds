"""Cuts the real paper shelf labels out of the photos, straightened, 14 px per mm. work/tags_raw.npz and a sheet with a pixel scale."""
import sys,json,cv2,numpy as np
sys.path.insert(0,'.'); import spines as S
T=json.load(open('spines.json'))
# corners on the 900 px high flattened view: head left, head right, foot right, foot left
Q={'57472466':[(13,783),(130,775),(129,889),(14,895)],'60651249':[(25,807),(115,811),(112,885),(23,880)],'62401888':[(16,809),(103,810),(102,897),(12,893)],'72160096':[(4,809),(118,811),(114,891),(4,886)],
   '81994888':[(29,760),(165,767),(162,873),(27,869)],'81995700':[(22,772),(147,782),(140,886),(17,874)],'71609045':[(58,796),(131,797),(130,862),(58,858)]}
o={}; ims=[]
for k,q in Q.items():
    v=T[k]; im=S.photo(k); h,w=im.shape[:2]; c=np.array(v['q'],np.float32)*(w/1000,h/1000); W=int(round(v['mm']*S.PX*((np.linalg.norm(c[0]-c[1])+np.linalg.norm(c[3]-c[2]))/(np.linalg.norm(c[0]-c[3])+np.linalg.norm(c[1]-c[2])))*v.get('wide',1.))); H=int(v['mm']*S.PX)
    M=cv2.getPerspectiveTransform(np.array(((0,0),(1,0),(1,1),(0,1)),np.float32),c.astype(np.float32)); a=np.array(q,np.float32)/900; a[:,0]*=H/W
    p=cv2.perspectiveTransform(a[None],M)[0]; mm=v['mm']/900; tw,th=int(np.linalg.norm(np.subtract(q[0],q[1]))*mm*14),int(np.linalg.norm(np.subtract(q[0],q[3]))*mm*14)
    t=cv2.warpPerspective(im,cv2.getPerspectiveTransform(p.astype(np.float32),np.array(((0,0),(tw,0),(tw,th),(0,th)),np.float32)),(tw,th),flags=cv2.INTER_AREA); o[k]=t
    g=cv2.copyMakeBorder(t,30,10,34,10,cv2.BORDER_CONSTANT,value=(255,255,255)); cv2.putText(g,k,(34,12),0,.4,(0,0,200),1)
    for x in range(0,tw,20): cv2.line(g,(34+x,30-(9 if x%100==0 else 4)),(34+x,30),(0,0,0),1)
    for y in range(0,th,20): cv2.line(g,(34-(9 if y%100==0 else 4),30+y),(34,30+y),(0,0,0),1)
    ims.append(g); print(k,tw,th)
np.savez(  'work/tags_raw.npz',**o); H=max(i.shape[0] for i in ims); cv2.imwrite('work/look/tags.jpg',cv2.hconcat([cv2.copyMakeBorder(i,0,H-i.shape[0],0,0,cv2.BORDER_CONSTANT,value=(255,255,255)) for i in ims]),[1,92])
