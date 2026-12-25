import zlib,base64,io,textwrap
def pack():
    folder=Path('out/render').absolute();folder.mkdir(parents=True,exist_ok=True)
    (folder/'frames').mkdir(exist_ok=True)
    def write(name,s):
        t=b.data.texts.new(name);t.write(s);t.use_fake_user=True
    def binary(name,s):
        data=base64.b64encode(zlib.compress(s,1)).decode('ascii')
        write(name,'\n'.join(data[i:i+3072] for i in range(0,len(data),3072)))
    def ref(socket):
        if socket is None:return
        n=socket.node
        m=next(m for m in b.data.materials if m.node_tree==socket.id_data)
        m.use_fake_user=True
        return [m.name,n.name,list(n.outputs if socket.is_output else n.inputs).index(socket),socket.is_output]
    for m in (edge,eye,splash):m.use_fake_user=True
    links=dict(objects={k:globals()[k].name for k in ['lid','swells','flat','lattice','flurry','bubbles']},cars=[c.name for c in coaches],veins=[v.name for v in veins],
        edge=edge.name,eye=eye.name,splash=splash.name,liquidFrames=liquidFrames,fog=ref(fog),fades=[(i,ref(a),ref(h),ref(l)) for i,a,h,l in fades])
    write('links.json',json.dumps(links))
    buf=io.BytesIO()
    np.savez(buf,**{k:globals()[k] for k in ['E','er','snow','wind','flakebase','V','ind','faceCell','matIds','LV','release']})
    binary('rig.npz',buf.getvalue())
    for f in range(277,N):
        for prefix in (['','b']+(['r'] if f>=288 else [])+(['l'] if f in liquidFrames else [])):
            file=Path('work')/('%s%04d.npz'%(prefix,f))
            binary(file.name,file.read_bytes())
        if f%30==0:print('BAKED',f,flush=True)
    def section(name,start='',end=None):
        s=Path('src/'+name+'.py').read_text()
        return s[s.index(start):s.index(end) if end else len(s)]+'\n'
    funcs=section('motion')+section('sea','sheet=None')+section('film','def obj','def tube')+section('hero','def lidverts','lid=grid')+section('hero','def awake')+section('detail','def rail','for k in [-.19')+section('detail','def details','# Distant')+section('film','def particles','if Path(\'src/hero.py\')')
    write('render.py',section('playback').replace('# FUNCTIONS',funcs.replace("np.load('work/","unpack('work/")))
    update(0)
    rr.filepath='//frames/frame_'
    b.ops.file.pack_all()
    for im in b.data.images:
        if im.source=='FILE':assert im.packed_file,im.name
    sc['instructions']='Run the embedded render.py with --python-text render.py -- 0 449 to apply simulation caches before each frame.'
    b.context.preferences.filepaths.save_version=0
    b.ops.wm.save_as_mainfile(filepath=str(folder/'final.blend'),compress=True)
pack()
