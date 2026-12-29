"""Builds the whole hall in Blender 5.3.1 and renders frames of the walk. film.py starts it. It needs an NVIDIA card with OptiX.
blender -b --factory-startup --python-exit-code 1 -P render.py -- mode=hall out=work/film frames=0-719 w=1920 spp=400 denoise=2
mode=grey gives a fast grey preview."""
import os
from pathlib import Path
import sys
import time
from math import radians
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
import layout as L

def frames(spec):
    out=[]
    for q in spec.split(','):
        q,sep,st=q.partition('/')
        a,_,b=q.partition('-')
        out.extend(range(int(a),int(b or a)+1,int(st or 1)))
    if not out or min(out)<0 or max(out)>=L.COUNT:
        raise ValueError(f'Frames must be 0..{L.COUNT-1}')
    return sorted(set(out))

def settings(scene,width,spp,grey,denoise,ext,blur):
    import bpy
    # Never fall back to a CPU render.
    s=scene
    s.render.engine='CYCLES'
    prefs=bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type='OPTIX'
    prefs.refresh_devices()
    for device in prefs.devices: device.use=device.type=='OPTIX'
    gpu=[d.name for d in prefs.devices if d.use]
    if not gpu: raise RuntimeError('No OptiX GPU available')
    print('GPU',gpu,flush=True)
    c=s.cycles
    c.device='GPU'
    c.samples=spp
    c.use_adaptive_sampling=spp>=32
    c.adaptive_threshold=.008 if spp>=256 else .022
    c.adaptive_min_samples=min(32,spp)
    c.max_bounces=5 if grey else 12
    c.diffuse_bounces=2 if grey else 6
    c.glossy_bounces=2 if grey else 5
    c.transmission_bounces=6
    c.transparent_max_bounces=14
    c.volume_bounces=0
    c.sample_clamp_indirect=12
    c.caustics_reflective=False
    c.caustics_refractive=False
    c.use_light_tree=True
    c.blur_glossy=.26
    c.use_denoising=denoise
    if denoise:
        c.denoiser='OPENIMAGEDENOISE'
        c.denoising_use_gpu=True
        c.denoising_input_passes='RGB_ALBEDO_NORMAL'
        c.denoising_prefilter='FAST' if grey else 'ACCURATE'
    r=s.render
    r.use_persistent_data=True
    r.filter_size=1.04 if not grey else 1.5
    r.use_motion_blur=blur
    r.motion_blur_shutter=.44
    r.resolution_x=width
    r.resolution_y=width*9//16
    r.resolution_percentage=100
    r.fps=L.FPS
    s.frame_start=0
    s.frame_end=L.COUNT-1
    s.view_settings.view_transform='AgX'
    i=r.image_settings
    i.file_format={'jpg':'JPEG','png':'PNG','exr':'OPEN_EXR'}[ext]
    i.color_mode='RGB'
    i.color_depth='16' if ext=='exr' else '8'
    if ext=='exr': i.exr_codec='ZIP'
    if ext=='jpg': i.quality=93

def camera(s,keys):
    import bpy
    from mathutils import Vector, Quaternion
    from forms import put,stamp
    d=bpy.data.cameras.new('POV')
    s.camera=o=put('POV',d)
    d.sensor_fit='HORIZONTAL'
    d.sensor_width=L.SENSOR
    d.lens=L.LENS
    d.clip_start=.016
    d.clip_end=160
    d.dof.use_dof=True
    d.dof.aperture_fstop=L.FSTOP
    d.dof.aperture_blades=9
    o.rotation_mode='QUATERNION'
    prev=None
    for f in keys:
        p,yaw,pitch,roll,focus=L.camera(L.clock(f))
        o.location=p
        q=(Quaternion((0,0,1),radians(-yaw)) @ Quaternion((1,0,0),radians(90+pitch))
            @ Quaternion((0,0,1),radians(roll)))
        if prev is not None and q.dot(prev)<0: q.negate()
        prev=q
        o.rotation_quaternion=q
        stamp(o,f,'location','rotation_quaternion')
        d.dof.focus_distance=focus
        d.dof.keyframe_insert(data_path='focus_distance',frame=f)

def store_both(s):
    i=s.render.image_settings
    if hasattr(i,'media_type'): i.media_type='MULTI_LAYER_IMAGE'
    i.file_format='OPEN_EXR_MULTILAYER'; i.color_depth='16'; i.exr_codec='ZIP'
    for v in s.view_layers: v.cycles.denoising_store_passes=True

def split(many,file):
    """Takes the clean and the noisy picture out of the big file and deletes it."""
    import OpenImageIO as oiio, numpy as np
    f=oiio.ImageInput.open(str(many)); found={}; n=0
    while f.seek_subimage(n,0):          # every layer is a part of its own
        spec=f.spec(); names=list(spec.channelnames); n+=1
        for part in ('Combined','Noisy Image'):
            k=[j for c in 'RGB' for j,m in enumerate(names) if m.endswith(f'{part}.{c}')]
            if len(k)==3: found[part]=np.ascontiguousarray(f.read_image(n-1,0,0,spec.nchannels,oiio.FLOAT).reshape(spec.height,spec.width,-1)[...,k])
    f.close()
    for part,to in (('Combined',file),('Noisy Image',file.with_name(file.stem+'_raw.exr'))):
        a=found[part]; out=oiio.ImageSpec(a.shape[1],a.shape[0],3,oiio.HALF); out.channelnames=('R','G','B'); out.attribute('compression','zip'); tmp=file.with_name('part_'+to.name)
        o=oiio.ImageOutput.create(str(tmp)); assert o.open(str(tmp),out) and o.write_image(a),oiio.geterror(); o.close(); os.replace(tmp,to)
    os.remove(many)

def main(args):
    import bpy, daylight
    t0=time.time()
    allowed={'mode','out','frames','w','spp','ev','ext','blur','check','denoise'}
    if args.keys()-allowed: raise ValueError(args.keys()-allowed)
    mode=args['mode']
    if mode not in ('grey','hall'): raise ValueError(mode)
    grey=mode=='grey'
    ext=args.get('ext','jpg' if grey else 'exr')
    od=(ROOT/args['out']).resolve()
    if not od.is_relative_to(ROOT/'work'): raise ValueError('Use work/ subfolders')
    od.mkdir(exist_ok=True,parents=True)
    spec=args.get('frames',str(L.HALL_FRAME if mode=='hall' else 0))
    # frames=@FILE keeps the order of the file.
    selected=list(dict.fromkeys(int(v) for v in (ROOT/spec[1:]).read_text().split())) if spec[0]=='@' else frames(spec)
    if not selected or min(selected)<0 or max(selected)>=L.COUNT: raise ValueError('Frames')
    todo=[f for f in selected if not (od/f'{f:04d}.{ext}').exists()]
    if not todo:
        print('Already done',od)
        return
    # The curve between two keys depends on the keys beside them. A frame with only its own three keys gets a longer motion blur than in the running film.
    keys=list(range(-1,L.COUNT+1)) if spec[0]=='@' else sorted({f+delta for f in todo for delta in (-1,0,1)})
    width=int(args.get('w',640 if grey else L.WIDTH))
    if width%16 or width<160: raise ValueError('Use a width divisible by 16')
    spp=int(args.get('spp',6 if grey else 64))
    if spp<1: raise ValueError('Positive samples required')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    settings(s,width,spp,grey,bool(int(args.get('denoise',1))),ext,
             bool(int(args.get('blur',1))))
    both=int(args.get('denoise',1))==2
    if both: store_both(s)
    import hall,action,walker
    bulbs=hall.build(grey=grey)
    action.build(grey,keys)
    walker.build(grey,keys)
    daylight.sky(s,grey,False,bulbs)
    camera(s,keys)
    print('BUILT',mode,len(s.objects),'objects',sum(len(m.polygons) for m in bpy.data.meshes),
          'faces',round(time.time()-t0,2),'s',flush=True)
    if int(args.get('check',0)): return
    # A frame gets its name only when it is complete.
    for f in todo:
        if (od/f'{f:04d}.{ext}').exists(): continue
        tic=time.time()
        s.frame_set(f)
        ev=float(args.get('ev',0))
        ev+=L.exposure(L.clock(f))+(.75 if grey else 2.48)
        s.view_settings.exposure=ev
        s.render.motion_blur_shutter=L.shutter(f)
        tmp=od/f'tmp_{f:04d}.{ext}'
        s.render.filepath=str(tmp)
        bpy.ops.render.render(write_still=True)
        if both: split(tmp,od/f'{f:04d}.{ext}')
        else: os.replace(tmp,od/f'{f:04d}.{ext}')
        with (od/'times.txt').open('a') as log:
            log.write(f'{f} {time.time()-tic:.3f} {ev:.3f}\n')
        if not grey or f%30==0: print('SAVED',f,round(time.time()-tic,2),flush=True)
    print('TOTAL',len(todo),'frames',round(time.time()-t0,2),'s',flush=True)

if __name__=='__main__':
    main(dict(v.split('=',1) for v in sys.argv[sys.argv.index('--')+1:]))
