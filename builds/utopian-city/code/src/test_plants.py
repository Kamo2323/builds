"""See every plant in the film's light: tools/bl.sh src/test_plants.py out_dir   Writes trees (0), shrubs (1) and far versions (2)."""
from core import *
import look, mats as M
from card import take_lock, drop_lock
a = sys.argv[sys.argv.index('--') + 1:]; s = fresh(); PL = lib('plants'); ROWS = [(('tree_green', 4, 9.5), ('tree_jaca', 3, 10), ('tree_olive', 2, 5.5), ('tree_orange', 3, 3.6)), (('bush', 3, 1.8), ('bush_magenta', 3, 1.8), ('bush_white', 1, 1.8), ('bush_purple', 1, 1.8), ('bloom', 4, .6), ('vine', 1, 2.6), ('vine_flower', 1, 2.6)), (('tree_green_far', 4, 9.5), ('tree_jaca_far', 3, 10), ('tree_green_mid', 2, 9.5), ('tree_green_low', 2, 9.5))]
m = Mesh(); m.raw([(-300, -300, 0), (300, -300, 0), (300, 300, 0), (-300, 300, 0)], [(0, 1, 2, 3)], M.lawn()); m.make('g'); look.world(s); look.sun(); look.settings(s, 2200, 40, False); s.render.resolution_y = 560; cam = put('Cam', D.cameras.new('Cam')); s.camera = cam; take_lock()
for r, row in enumerate(ROWS):
    x = 0; ob = []
    for n, k, w in row:
        for i in range(k):
            c = D.collections.new('one'); c.objects.link(PL[n].objects[i % len(PL[n].objects)]); ob.append(inst(c, (x + w / 2, 0, 3.3 if 'vine' in n else 0), 0, 1)); x += w
    h = x * 560 / 2200; cam.data.lens = 85; dist = x * 85 / 36; cam.location = (x / 2 + dist * .25, -dist * .96, h * .62); cam.rotation_euler = (V((x / 2, 0, h * .46)) - cam.location).to_track_quat('-Z', 'Y').to_euler(); cam.data.clip_end = 5000; s.render.filepath = str(ROOT / a[0] / f'f000{r}.exr'); bpy.ops.render.render(write_still=True); [D.objects.remove(o) for o in ob]
drop_lock()
