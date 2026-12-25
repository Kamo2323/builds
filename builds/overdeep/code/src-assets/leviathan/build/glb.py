# Packs mesh, rig and textures into app/public/assets/leviathan.glb. args: clay (no textures)
from shape import *; import json,struct,sys,io
OUT=os.path.join(ROOT,'app','public','assets','leviathan.glb')
def main(clay):
    z=np.load(TMP+'/mesh.npz'); rig=json.load(open(TMP+'/rig.json')); bin_=bytearray(); bv=[];ac=[]
    def view(b,target=None):
        while len(bin_)%4: bin_.append(0)
        v=dict(buffer=0,byteOffset=len(bin_),byteLength=len(b)); 
        if target: v['target']=target
        bin_.extend(b); bv.append(v); return len(bv)-1
    def acc(a,typ,ct,target,norm=False,mm=False):
        d=dict(bufferView=view(a.tobytes(),target),componentType=ct,count=len(a) if typ!='SCALAR' else a.size,type=typ)
        if norm: d['normalized']=True
        if mm: d['min']=a.min(0).tolist(); d['max']=a.max(0).tolist()
        ac.append(d); return len(ac)-1
    imgs=[];tex=[];mats=[]
    def fit(p,n):  # what goes into video memory: colour and normal at full size, the masks at half, the lights at a quarter. The body is long and thin, so half its width is enough
        from PIL import Image; Image.MAX_IMAGE_PIXELS=None; im=Image.open(p); w,h=im.size; k=n.split('.')[0].split('_')[1]; W=min(w,{'orm':2048,'emit':1024}.get(k,4096)); H=W; W=W//2 if n.startswith('body') and w>2048 else W
        if (W,H)==(w,h): return p
        q=TMP+'/fit_'+n; im.resize((W,H),Image.BOX if w%W==0 else Image.LANCZOS).save(q,quality=88,method=4); return q
    def image(n):
        p=TMP+'/'+n
        if clay or not os.path.exists(p): return None
        p=fit(p,n)
        imgs.append(dict(name=n.split('.')[0],bufferView=view(open(p,'rb').read()),mimeType='image/webp' if n.endswith('webp') else 'image/jpeg')); t=dict(sampler=0); 
        if n.endswith('webp'): t['extensions']={'EXT_texture_webp':dict(source=len(imgs)-1)}
        else: t['source']=len(imgs)-1
        tex.append(t); return len(tex)-1
    shared={}
    for m,pre,extra in (('head','head',{}),('body','body',{}),('fins','fins',dict(doubleSided=True,alphaMode='MASK',alphaCutoff=.4)),('harness','fins',dict(doubleSided=True))):
        d=dict(name='leviathan_'+m,pbrMetallicRoughness=dict(baseColorFactor=[1,1,1,1],metallicFactor=0 if m!='harness' else 1,roughnessFactor=.6 if clay else 1),**extra)
        if pre not in shared: shared[pre]=[image(f'{pre}_{k}.webp') for k in ('color','normal','orm','emit')]
        c,n,o,e=shared[pre]
        if c is not None: d['pbrMetallicRoughness']['baseColorTexture']=dict(index=c)
        if n is not None: d['normalTexture']=dict(index=n)
        if o is not None: d['pbrMetallicRoughness']['metallicRoughnessTexture']=dict(index=o); d['occlusionTexture']=dict(index=o)
        if e is not None: d['emissiveTexture']=dict(index=e); d['emissiveFactor']=[1,1,1]
        mats.append(d)
    nodes=[];meshes=[]; tot=[]
    for lod in (0,1):
        ch=[]
        for mi,k in enumerate(('head','body','fins','harness')):
            g={a:z[f'{k}{lod}_{a}'] for a in 'pntbi'}; i=g['i'].reshape(-1); u16=len(g['p'])<65536
            at=dict(POSITION=acc(g['p'],'VEC3',5126,34962,mm=True),NORMAL=acc((np.concatenate([g['n'],np.zeros((len(g['n']),1),F)],1)*127).round().astype(np.int8)[:, :3].copy() if 0 else g['n'],'VEC3',5126,34962),TEXCOORD_0=acc(g['t'],'VEC2',5126,34962),_BIND=acc(g['b'],'VEC4',5126,34962))
            if f'{k}{lod}_o' in z: at['_OCC']=acc(z[f'{k}{lod}_o'].reshape(-1,1),'SCALAR',5126,34962)
            meshes.append(dict(name=f'{k}_{lod}',primitives=[dict(attributes=at,indices=acc(i.astype(np.uint16) if u16 else i.astype(np.uint32),'SCALAR',5123 if u16 else 5125,34963),material=mi)])); nodes.append(dict(name=f'{k}_lod{lod}',mesh=len(meshes)-1)); ch.append(len(nodes)-1); tot.append((k,lod,len(i)//3))
        nodes.append(dict(name=f'lod{lod}',children=ch))
    root=[i for i,n in enumerate(nodes) if n['name'] in ('lod0','lod1')]; nodes.append(dict(name='leviathan',children=root,extras=dict(rig=rig)))
    j=dict(asset=dict(version='2.0',generator='leviathan/glb.py'),scene=0,scenes=[dict(nodes=[len(nodes)-1])],nodes=nodes,meshes=meshes,materials=mats,accessors=ac,bufferViews=bv,buffers=[dict(byteLength=len(bin_))])
    if tex: j.update(textures=tex,images=imgs,samplers=[dict(magFilter=9729,minFilter=9987,wrapS=10497,wrapT=10497)],extensionsUsed=['EXT_texture_webp'],extensionsRequired=['EXT_texture_webp'])
    js=json.dumps(j,separators=(',',':')).encode(); js+=b' '*(-len(js)%4); bin_.extend(b'\0'*(-len(bin_)%4)); n=12+8+len(js)+8+len(bin_)
    open(OUT,'wb').write(struct.pack('<III',0x46546C67,2,n)+struct.pack('<II',len(js),0x4E4F534A)+js+struct.pack('<II',len(bin_),0x004E4942)+bin_); print('glb',round(n/1e6,1),'MB',tot)
if __name__=='__main__': main('clay' in sys.argv)
