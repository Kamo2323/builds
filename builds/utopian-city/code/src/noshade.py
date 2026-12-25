"""Frames 30 to 58 again without the shadow of the flower boat, which looked like a whale in the water: tools/bl.sh src/noshade.py OUT FRAMES
Only the water where the shadow lay is rendered. The outline of the boat goes into boat.json, so that the boat itself stays as it was. tools/patch.py puts it into the finished raw frames."""
from core import *
import card, json, numpy as np
from bpy_extras.object_utils import world_to_camera_view as wcv
a = sys.argv[sys.argv.index('--') + 1:]; out = Path(a[0]); out.mkdir(parents=True, exist_ok=True); F = [f for q in a[1].split(',') for f in (range(int(q.split('-')[0]), int(q.split('-')[1]) + 1) if '-' in q else [int(q)])]
F = [f for f in F if not (out / f'f{f:04d}.exr').exists()]; print('INFO left', len(F), flush=True)
if F:
    card.take_lock(); bpy.ops.wm.open_mainfile(filepath=str(WORK / 'pack/film.blend'), load_ui=False); s = bpy.context.scene; s.frame_set(50); cam = s.camera
    B = sorted((((o.matrix_world.translation - cam.matrix_world.translation).length, o.name) for o in s.objects if o.instance_collection and o.instance_collection.name.startswith('boat_open')))[:3]; print('INFO near boats', [(round(d, 1), n, [round(x, 3) for x in wcv(s, cam, bpy.data.objects[n].matrix_world.translation)]) for d, n in B], flush=True)
    boat = bpy.data.objects[B[0][1]]; boat.visible_shadow = False
    V = np.concatenate([np.array([o.matrix_world @ v.co for v in o.data.vertices])[::7] for o in boat.instance_collection.all_objects if o.type == 'MESH']); jf = out / 'boat.json'; J = json.loads(jf.read_text()) if jf.exists() else {}
    s.render.use_border = True; s.render.use_crop_to_border = False
    def box(s, *_):
        p = wcv(s, s.camera, boat.matrix_world.translation); q = 7.5 / max(p.z, 1); lo = lambda x: min(max(0, x), .9); hi = lambda x: max(min(1, x), .1)      # the shadow falls towards the camera and to the right of the boat
        s.render.border_min_x = lo(p.x + .02 * q); s.render.border_max_x = hi(p.x + .95 * q); s.render.border_min_y = lo(p.y - .8 * q); s.render.border_max_y = hi(p.y + .25 * q)
    for f in F:
        J[str(f)] = []
        for z in (-.35, 0, .35):      # with the way it moves while the shutter is open
            s.frame_set(f if z >= 0 else f - 1, subframe=z % 1); M = np.array(s.camera.calc_matrix_camera(bpy.context.evaluated_depsgraph_get(), x=1920, y=1080) @ s.camera.matrix_world.inverted() @ boat.matrix_world); X = np.c_[V, np.ones(len(V))] @ M.T; X = X[X[:, 3] > .3]
            if len(X): e = X[:, :2] / X[:, 3:]; h = np.c_[(e[:, 0] + 1) * 960, (1 - e[:, 1]) * 540]; J[str(f)] += h[np.unique(np.concatenate([[np.argmax(h @ (np.cos(k), np.sin(k)))] for k in np.linspace(0, 6.28, 48)]))].round(1).tolist()
    jf.write_text(json.dumps(J))
    bpy.app.handlers.frame_change_post.append(box)
    os.environ['HOLD'] = '240'; sys.argv = ['farm', '--', str(out), ','.join(map(str, F)), '1920', '200', '.03']
    exec(compile((ROOT / 'src/farm.py').read_text(encoding='utf8'), 'farm.py', 'exec'), {'__name__': '__main__'})
