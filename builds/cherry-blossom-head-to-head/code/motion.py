import sys,os
sys.path.insert(0,os.getcwd())
from core import *
import importlib, ctypes, subprocess, argparse, struct
from contextlib import contextmanager

@contextmanager
def awake():
 if os.name=='nt':
  if not ctypes.windll.kernel32.SetThreadExecutionState(0x80000001):raise RuntimeError('Sleep guard unavailable')
 try:yield
 finally:
  if os.name=='nt':ctypes.windll.kernel32.SetThreadExecutionState(0x80000000)

def bake(camera,path):
 import life,tea,transit
 targets=[camera,tea.drop,*life.drifts,*transit.trains]
 for parent,kids,*_ in life.birds:targets.extend([parent,*kids])
 for o,a,b,*_ in life.fish:targets.extend([o,a,b])
 frames=np.arange(-1,901)
 poses=np.empty((len(frames),len(targets),9))
 for i,f in enumerate(frames):
  t=int(f%900)/30
  x,y,z,yaw,pitch,bank,*_=path[f%900]
  camera.location=(x,y,z)
  camera.rotation_euler=(Matrix.Rotation(-radians(yaw),3,'Z')@Matrix.Rotation(radians(90+pitch),3,'X')@Matrix.Rotation(radians(bank),3,'Z')).to_euler()
  life.animate(t,False);transit.express(t);tea.animate(t)
  for j,o in enumerate(targets):poses[i,j]=(*o.location,*o.rotation_euler,*o.scale)
 poses[:,:,3:6]=np.unwrap(poses[:,:,3:6],axis=0)
 # Explicit linear F-curves give Cycles subframe transforms, including the seam.
 for j,o in enumerate(targets):
  action=bpy.data.actions.new(o.name)
  slot=action.slots.new('OBJECT',o.name)
  bag=action.layers.new('Motion').strips.new(type='KEYFRAME').channelbags.new(slot)
  for k in range(9):
   v=poses[:,j,k]
   if np.ptp(v)==0:continue
   fc=bag.fcurves.new(['location','rotation_euler','scale'][k//3],index=k%3)
   fc.keyframe_points.add(len(frames))
   fc.keyframe_points.foreach_set('co',np.stack([frames,v],axis=1).astype(np.float32).ravel())
   for key in fc.keyframe_points:key.interpolation='LINEAR'
   fc.update()
  ad=o.animation_data_create();ad.action=action;ad.action_slot=slot
 print('Animated transforms',len(targets),'shutter',scene.render.motion_blur_shutter,flush=True)
 return targets,poses

def pc_limit():
 file=Path('work/PC_UPTO.txt')
 while True:
  try:
   raw=file.read_bytes()
   n=int(raw.decode('utf-16' if raw.startswith((b'\xff\xfe',b'\xfe\xff')) else 'utf-8-sig').strip())
   if 0<=n<=900:return n
  except (ValueError,OSError):pass
  print('Waiting for valid PC_UPTO',flush=True)
  time.sleep(1)

def main():
 ap=argparse.ArgumentParser()
 ap.add_argument('--start',type=int,default=0);ap.add_argument('--end',type=int,default=898)
 ap.add_argument('--samples',type=int,default=64);ap.add_argument('--threshold',type=float,default=.025)
 ap.add_argument('--dir',default='work/preview')
 ap.add_argument('--mode',choices=['preview','bench','clip','pc'],required=True)
 a=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
 assert 0<=a.start<=a.end<=899 and a.samples>0 and 0<a.threshold<1
 preview=a.mode=='preview'
 dest=Path(a.dir);dest.mkdir(exist_ok=True,parents=True)
 width=640 if preview else 1920
 p=bpy.context.preferences.addons['cycles'].preferences
 p.compute_device_type='OPTIX';p.refresh_devices()
 for d in p.devices:d.use=d.type=='OPTIX'
 assert any(d.use for d in p.devices),'OptiX GPU required'
 print('OptiX',[d.name for d in p.devices if d.use],flush=True)
 cy.device='GPU';cy.use_adaptive_sampling=True
 r=scene.render;r.resolution_x=width;r.resolution_y=width*9//16
 r.use_motion_blur=True;r.motion_blur_shutter=.30
 r.image_settings.compression=15
 cy.adaptive_min_samples=4 if preview else 12
 if preview:
  cy.max_bounces=3;cy.glossy_bounces=1;cy.diffuse_bounces=1
  cy.use_light_tree=False
 camera=scene.camera=obj('Swallow',bpy.data.cameras.new('Swallow'))
 cam=camera.data;cam.clip_start=.016;cam.clip_end=4800;cam.dof.use_dof=True;cam.dof.aperture_blades=9
 path=np.load('work/path.npy')
 mods=[importlib.import_module(n) for n in ('world','flora','district','tea','life','polish')]
 import transit
 transit.test_buildings()
 targets,poses=bake(camera,path)
 pc=a.mode=='pc'
 previous=None
 if pc:
  assert a.samples==48 and a.threshold==.03 and len(targets)==55
  r.use_persistent_data=True
  print('PC persistent',r.use_persistent_data,'limit',pc_limit(),flush=True)
 def one(f,samples,threshold,file):
  nonlocal previous
  if file.exists() and file.stat().st_size>1000:
   with file.open('rb') as fp:
    header=fp.read(24);fp.seek(-12,2)
    if header[16:]==struct.pack('>II',width,width*9//16) and fp.read()[4:8]==b'IEND':
     print('SKIP',f,flush=True);return
  cy.samples=samples;cy.adaptive_threshold=threshold
  t=f/30
  cam.lens,cam.dof.focus_distance,cam.dof.aperture_fstop=path[f,6:]
  for mod in mods:
   if hasattr(mod,'animate'):mod.animate(t)
  scene.frame_set(f)
  assert np.linalg.norm(np.array(camera.location)-path[f,:3])<.001
  if pc:
   dg=bpy.context.evaluated_depsgraph_get()
   def read(o):return (*o.location,*o.rotation_euler,*o.scale)
   now=np.array([read(o.evaluated_get(dg)) for o in targets])
   if previous is not None:
    last,before=previous
    expected=np.max(abs(poses[f+1]-poses[last+1]),axis=1)>1.e-5
    frozen=np.flatnonzero(expected & (np.max(abs(now-before),axis=1)==0))
    print('POSE',last,f,'moving',sum(expected),'checked',len(now),'frozen',frozen.tolist(),flush=True)
    if len(frozen):
     r.use_persistent_data=False
     scene.frame_set(f)
   previous=f,now
  tmp=file.with_suffix('.partial.png')
  r.filepath=str(tmp.absolute())
  then=time.perf_counter()
  bpy.ops.render.render(write_still=True)
  tmp.replace(file)
  print('TIMING',f,samples,threshold,round(time.perf_counter()-then,3),file.as_posix(),flush=True)
 if pc:
  for f in range(900):
   if f>=pc_limit():break
   one(f,48,.03,dest/f'f{f:04d}.png')
   if f==3 and pc_limit()>4:one(450,48,.03,Path('out/ref_f0450_48.png'))
  print('PC finished',time.ctime(),flush=True)
 elif a.mode=='bench':
  for n,th in [(48,.03),(64,.025)]:
   for f in [150,255,660]:
    one(f,n,th,Path('out' if n==64 else 'work')/f'astra-cbc-mb{n}-{f/30:.1f}s.png')
  one(450,64,.025,Path('work/ref_f0450.png'))
 else:
  for f in range(a.start,a.end+1,2 if preview else 1):
   one(f,a.samples,a.threshold,dest/f'f{f:04d}.png')
with awake():main()
