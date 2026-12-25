import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rlib import *; import view
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..')); T = ROOT+'/temp/rifle/'
shots = sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.open_mainfile(filepath=T+'rifle_geo.blend'); bpy.ops.preferences.addon_enable(module='cycles')
cam = view.setup(spp=48); view.simple_mats()
S = dict(hip=dict(M=view.cam_from_pose(**view.HIP), res=(1280, 720)), left=dict(eye=(-1.3, .13, .15), at=(0, .14, .03), fov=30, res=(1400, 700)), right=dict(eye=(1.1, -.2, .35), at=(0, .14, .03), fov=34, res=(1400, 700)),
         top=dict(eye=(-.35, -.15, 1.0), at=(0, .14, .05), fov=36, res=(1400, 700)), cham=dict(eye=(-.17, -.13, .20), at=(-.03, .06, .085), fov=40, res=(1000, 700)), front=dict(eye=(-.32, .62, .18), at=(-.0, .40, .065), fov=34, res=(1000, 700)),
         rear=dict(eye=(-.13, -.26, .17), at=(-.01, -.02, .065), fov=40, res=(1000, 700)), ads=dict(eye=(0, -.125, .131), at=(0, 1, .131), fov=55, res=(1280, 720)))
for s in shots: view.shoot(cam, T+'out/b_%s.png' % s, **S[s])
