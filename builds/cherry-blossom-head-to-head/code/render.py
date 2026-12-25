import sys,os,time
sys.path.insert(0,os.getcwd())
from core import *
import importlib,ctypes,subprocess
if os.name=='nt':ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)
p=bpy.context.preferences.addons['cycles'].preferences
p.compute_device_type='OPTIX';p.refresh_devices()
for d in p.devices:d.use=d.type=='OPTIX'
assert any(d.use for d in p.devices)
cy.device='GPU'
start=time.time()
path=np.load('work/path.npy')
camera=scene.camera=obj('Swallow',bpy.data.cameras.new('Swallow'))
cam=camera.data;cam.clip_start=.016;cam.clip_end=4800;cam.dof.use_dof=True;cam.dof.aperture_blades=9
def pose(t):
 x,y,z,yaw,pitch,bank,lens,focus,fstop=path[round(t*30)%900]
 camera.location=(x,y,z)
 camera.rotation_euler=(Matrix.Rotation(-radians(yaw),3,'Z')@Matrix.Rotation(radians(90+pitch),3,'X')@Matrix.Rotation(radians(bank),3,'Z')).to_euler()
 cam.lens=lens;cam.dof.focus_distance=focus;cam.dof.aperture_fstop=fstop
args=sys.argv[sys.argv.index('--')+1:]
width,samples=map(int,args[:2]);batch=args[2]
scene.render.resolution_x=width;scene.render.resolution_y=width*9//16
cy.samples=samples
if width>=1920:
 cy.adaptive_threshold=.03 if batch in ('hero','revised') else .047
 cy.adaptive_min_samples=12 if batch in ('hero','revised') else 6
modules=[]
for name in ['world','flora','district','tea','life','polish']:
 if Path(name+'.py').exists():
  mod=importlib.import_module(name)
  modules.append(mod)
  print('Built',name,round(time.time()-start,2),len(scene.objects),flush=True)
from transit import test_buildings
test_buildings()
def update(t):
 t=t%30
 scene.frame_set(round(t*30))
 pose(t)
 for mod in modules:
  if hasattr(mod,'animate'):mod.animate(t)
if batch=='check':
 import check
 check.run(path,update)
else:
 for s in args[3:]:
  if batch=='frame':
   f=int(s);assert 0<=f<900
   t=f/30;file=f'work/frame-{f:04d}.png'
  else:
   t=float(s)
   prefix={'hero':'out/astra-cbc-r1-still-','revised':'work/r1canal'}.get(batch,'work/'+batch)
   file=prefix+f'{t:.1f}s.png'
  update(t)
  scene.render.filepath=str(ROOT/file)
  subprocess.run(['nvidia-smi','--query-gpu=memory.used,utilization.gpu,temperature.gpu','--format=csv'])
  b=time.time()
  bpy.ops.render.render(write_still=True)
  print('RENDER',file, width,samples,round(time.time()-b,3),flush=True)
if os.name=='nt':ctypes.windll.kernel32.SetThreadExecutionState(0x80000000)
