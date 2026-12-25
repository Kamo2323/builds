from core import *
import look
s = bpy.context.scene
for o in list(D.objects): D.objects.remove(o)
use('t'); names = ['gold', 'brass', 'copper', 'silver', 'bluesteel', 'ruby', 'ruby_w', 'emerald_s', 'emerald', 'teal', 'navy_s', 'ivory', 'iceblue_w', 'gemruby', 'gememerald', 'frost', 'snow', 'walnut', 'house0', 'win', 'velvet']
for i, n in enumerate(names):
    x, y = (i % 7 - 3) * 1.15, (i // 7 - 1) * 1.3; g = Geo(); g.add(lathe([(0, 0), (.42, 0), (.45, .03), (.45, .1), (.42, .13), (.34, .15), (.32, .3), (.2, .36), (0, .38)], 64), n); g.add(ball(.13, 32, (0, 0, .5)), n); g.make(n, loc(x, y, .1))
    one(gear(.5, 24, .07), ['gold', 'brass', 'steel'][i % 3], 'g', loc(x, y, 0))
one(box(20, 20, .2, .02, (0, 0, -.1)), 'navy_s', 'floor'); one(text('MERRY CHRISTMAS', .7, .08, .015), 'gold', 't', loc(0, -2.4, 0) @ rx(rad(35)))
look.world(s); look.rig((0, 0, 0), 4., -90); o = put('Cam', D.cameras.new('Cam')); s.camera = o; o.matrix_world = loc(0, -8.4, 6.2) @ (V((0, -.35, 0)) - V((0, -8.4, 6.2))).to_track_quat('-Z', 'Y').to_matrix().to_4x4(); o.data.lens = 50; look.settings(s, int(os.environ.get('W', '1280')), int(os.environ.get('SPP', '64')), False); s.render.filepath = str(WORK / 'tc' / '0000.exr'); bpy.ops.render.render(write_still=True); print('SAVED')
