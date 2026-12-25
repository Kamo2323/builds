# writes app/public/assets/stilt.glb straight from the arrays: skinned meshes at two levels of detail, one skeleton, textures
import json,struct,io,sys; from charts import *; from PIL import Image
Q=int(sys.argv[1]) if len(sys.argv)>1 else 88
buf=bytearray(); J=dict(asset=dict(version='2.0',generator='OVERDEEP stilt build'),scene=0,scenes=[dict(nodes=[0])],nodes=[],meshes=[],accessors=[],bufferViews=[],materials=[],textures=[],images=[],samplers=[dict(magFilter=9729,minFilter=9987,wrapS=10497,wrapT=10497)],skins=[],buffers=[])
def view(b,target=None):
    while len(buf)%4: buf.append(0)
    o=len(buf); buf.extend(b); d=dict(buffer=0,byteOffset=o,byteLength=len(b)); 
    if target: d['target']=target
    J['bufferViews'].append(d); return len(J['bufferViews'])-1
CT={np.dtype('float32'):5126,np.dtype('uint16'):5123,np.dtype('uint32'):5125,np.dtype('uint8'):5121}
def acc(a,ty,norm=False,target=34962,mm=False):
    d=dict(bufferView=view(a.tobytes(),target),componentType=CT[a.dtype],count=len(a) if a.ndim>1 or ty=='SCALAR' else 1,type=ty)
    if norm: d['normalized']=True
    if mm: d['min']=a.min(0).tolist(); d['max']=a.max(0).tolist()
    J['accessors'].append(d); return len(J['accessors'])-1
def image(name,im,q=None,png=False):
    b=io.BytesIO(); im.save(b,'PNG',optimize=True) if png else im.convert('RGB').save(b,'JPEG',quality=q or Q,subsampling=0 if 'nrm' in name else 2); J['images'].append(dict(name=name,mimeType='image/png' if png else 'image/jpeg',bufferView=view(b.getvalue()))); J['textures'].append(dict(name=name,source=len(J['images'])-1,sampler=0)); print(f'  {name} {im.size} {len(b.getvalue())/1e6:.2f} MB'); return len(J['textures'])-1
def mat(name,c,n,o,**k): J['materials'].append(dict(name=name,pbrMetallicRoughness=dict(baseColorTexture=dict(index=c),metallicRoughnessTexture=dict(index=o),metallicFactor=0,roughnessFactor=1),normalTexture=dict(index=n),occlusionTexture=dict(index=o),**k)); return len(J['materials'])-1
im=lambda a,s:Image.fromarray(np.ascontiguousarray(a)) if a.shape[0]==s else Image.fromarray(np.ascontiguousarray(a)).resize((s,s),Image.LANCZOS)
SZ=dict(low=(4096,4096,2048),high=(4096,2048,2048)); M={}
for k in ('low','high'): z={q:np.load(TMP+f'/tex_{k}_{q}.npy',mmap_mode='r') for q in 'cno'}; w=z['c'].shape[0]; s=[min(w,x) for x in SZ[k]]; M[k]=mat('stilt_'+k,image(k+'_col',im(z['c'],s[0])),image(k+'_nrm',im(z['n'],s[1])),image(k+'_orm',im(z['o'],s[2])))
M['sheet']=mat('stilt_sheet',image('sheet_col',Image.open(TMP+'/tex_sheet_c.png'),png=True),image('sheet_nrm',Image.open(TMP+'/tex_sheet_n.jpg'),90),image('sheet_orm',Image.open(TMP+'/tex_sheet_o.jpg'),90),alphaMode='MASK',alphaCutoff=.5,doubleSided=True)
if os.path.exists(TMP+'/tex_plant_c.png'): M['plant']=mat('stilt_plant',image('plant_col',Image.open(TMP+'/tex_plant_c.png'),png=True),image('plant_nrm',Image.open(TMP+'/tex_plant_n.jpg'),90),image('plant_orm',Image.open(TMP+'/tex_plant_o.jpg'),90),alphaMode='MASK',alphaCutoff=.4,doubleSided=True)
image('detail_nrm',Image.open(ROOT+'/dl/ph/tex/leather_white_nor_gl.jpg').convert('RGB').resize((1024,1024),Image.LANCZOS),90)
# skeleton
J['nodes'].append(dict(name='stilt',children=[1])); base=1
for n,h,p in BN: J['nodes'].append(dict(name=n,translation=[float(x) for x in (h-(HEADS[IX[p]] if p else 0))]))
for i,(n,h,p) in enumerate(BN):
    if p: J['nodes'][base+IX[p]].setdefault('children',[]).append(base+i)
ibm=np.repeat(np.eye(4,dtype=F)[None],len(BN),0); ibm[:,3,:3]=-HEADS; J['skins'].append(dict(name='stilt',joints=[base+i for i in range(len(BN))],skeleton=base,inverseBindMatrices=acc(ibm.reshape(-1,16),'MAT4',target=None)))
tot={}
for l in (0,1):
    z=dict(np.load(TMP+f'/mesh{l}.npz')); g=TMP+f'/garden{l}.npz'
    if os.path.exists(g): z.update(np.load(g))
    for k in ('low','high','sheet','barn','plant'):
        if k+'_v' not in z: continue
        a={q:z[f'{k}_{q}'] for q in ('v','n','t','uv','c','j','w','f')}; w=np.round(a['w']*255).astype(int); w[:,0]+=255-w.sum(1); idx=a['f'].astype(np.uint16 if len(a['v'])<65535 else np.uint32).reshape(-1)
        p=dict(attributes=dict(POSITION=acc(a['v'].astype(F),'VEC3',mm=True),NORMAL=acc(nrm(a['n']).astype(F),'VEC3'),TANGENT=acc(a['t'].astype(F),'VEC4'),TEXCOORD_0=acc(a['uv'].astype(F),'VEC2'),COLOR_0=acc(np.round(np.clip(a['c'],0,1)*255).astype(np.uint8),'VEC4',True),JOINTS_0=acc(a['j'].astype(np.uint8),'VEC4'),WEIGHTS_0=acc(w.astype(np.uint8),'VEC4',True)),indices=acc(idx,'SCALAR',target=34963),material=M.get(k,M['low'])); J['meshes'].append(dict(name=f'stilt_{k}_lod{l}',primitives=[p])); J['nodes'].append(dict(name=f'{k}_lod{l}',mesh=len(J['meshes'])-1,skin=0)); J['nodes'][0]['children'].append(len(J['nodes'])-1); tot.setdefault(l,{})[k]=len(a['f'])
while len(buf)%4: buf.append(0)
J['buffers'].append(dict(byteLength=len(buf))); j=json.dumps(J,separators=(',',':')).encode(); j+=b' '*(-len(j)%4); out=ROOT+'/app/public/assets/stilt.glb'
open(out,'wb').write(struct.pack('<III',0x46546C67,2,12+8+len(j)+8+len(buf))+struct.pack('<II',len(j),0x4E4F534A)+j+struct.pack('<II',len(buf),0x004E4942)+buf)
print('bones',len(BN),'triangles',{l:(sum(t.values()),t) for l,t in tot.items()},'size MB',round(os.path.getsize(out)/1e6,1))
