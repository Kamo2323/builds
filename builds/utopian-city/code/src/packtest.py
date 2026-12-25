"""Render a few frames from the packed film with the same program Colab uses: tools/bl.sh src/packtest.py work/pack/film.blend OUT FRAMES WIDTH SAMPLES THRESHOLD
The folders water and clouds must sit beside film.blend. Keep it short, it holds the card the whole time."""
from core import *
import card
a = sys.argv[sys.argv.index('--') + 1:]; card.take_lock()
bpy.ops.wm.open_mainfile(filepath=a[0], load_ui=False)
for i in D.images:
    if i.source == 'SEQUENCE': assert Path(bpy.path.abspath(i.filepath)).exists(), i.filepath
for v in D.volumes: assert Path(bpy.path.abspath(v.filepath)).exists(), v.filepath
sys.argv = ['farm', '--', *a[1:]]
exec(compile((ROOT / 'src/farm.py').read_text(encoding='utf8'), 'farm.py', 'exec'), {'__name__': '__main__'})
