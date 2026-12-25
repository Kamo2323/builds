# temp/fanback/fanback.glb -> app/public/assets/fanback.glb. puts the original texture files back into the GLB. Blender repacks ORM maps as PNG and fills blue, which holds the fin thickness, with 1
import struct,json,sys,os; from fb import TMP
P=os.path.abspath('../../../app/public/assets/fanback.glb')
def load(p): b=open(p,'rb').read(); n=struct.unpack('<I',b[12:16])[0]; return json.loads(b[20:20+n]),b[28+n:]
def finish(src,p):
    j,b=load(src); im={i['bufferView']:i for i in j['images']}; out=bytearray(); views=[]
    for k,v in enumerate(j['bufferViews']):
        d=b[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']]
        if k in im:
            i=im[k]; f=next(TMP+f"/{i['name']}.{e}" for e in ('jpg','png') if os.path.exists(TMP+f"/{i['name']}.{e}")); d=open(f,'rb').read(); i['mimeType']='image/jpeg' if f.endswith('jpg') else 'image/png'
        while len(out)%4: out.append(0)
        views.append({**v,'byteOffset':len(out),'byteLength':len(d)}); out+=d
    while len(out)%4: out.append(0)
    j['bufferViews']=views; j['buffers']=[{'byteLength':len(out)}]; j['asset']['generator']='OVERDEEP fanback build'
    for m in j['materials']:
        if m['name']=='fanback_fin': m['alphaCutoff']=.5
        if m['name']=='fanback_eye': m.setdefault('extensions',{})['KHR_materials_clearcoat']={'clearcoatFactor':1,'clearcoatRoughnessFactor':.03}
    s=json.dumps(j,separators=(',',':')).encode(); s+=b' '*(-len(s)%4); r=struct.pack('<4sII',b'glTF',2,28+len(s)+len(out))+struct.pack('<I4s',len(s),b'JSON')+s+struct.pack('<I4s',len(out),b'BIN\0')+bytes(out); open(p+'.tmp','wb').write(r); os.replace(p+'.tmp',p); print('glb',round(len(r)/1e6,1),'MB',{i['name']:(i['mimeType'][6:],round(views[i['bufferView']]['byteLength']/1e6,2)) for i in j['images']})
def check():
    """mesh, then skin, then raw GLB: each must be newer than the one before, or the textures belong to another mesh"""
    t=[(f,os.path.getmtime(TMP+'/'+f) if os.path.exists(TMP+'/'+f) else 0) for f in ('low0.npz','lods.npz','skin_color.jpg','fanback.glb')]
    for a,b in ((0,2),(1,3),(2,3)):
        if t[b][1]<=t[a][1]: sys.exit(f'STOP: {t[b][0]} is missing or older than {t[a][0]}. Run ./final.sh. The game file was not touched.')
if __name__=='__main__': check(); finish(TMP+'/fanback.glb',P)
