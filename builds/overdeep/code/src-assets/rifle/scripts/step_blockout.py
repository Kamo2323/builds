import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rlib import *; import rifle_model, view, time
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..')); T = ROOT+'/temp/rifle/'
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.preferences.addon_enable(module='cycles')
t = time.time(); N = rifle_model.build(); tot = 0
for k, o in N.items():
    finish(o); xf(o, M=Matrix.Scale(.001, 4)); n = tris(o); tot += n; print(k, n)
print('TOTAL', tot, 'time', round(time.time()-t, 1))
bpy.ops.wm.save_as_mainfile(filepath=T+'rifle_geo.blend')
