"""One 4 minute piece of the final render on this PC, from the packed film, with the same program the other machines use: tools/pcfinal.sh OUT ORDER
Takes the first frames of ORDER that are not in OUT yet. Frames fetched from other machines count as done."""
from core import *
import card
a = sys.argv[sys.argv.index('--') + 1:]; out = Path(a[0]); F = []
for q in a[1].split(','):
    v = [int(x) for x in q.split('-')]; F += v if len(v) == 1 else list(range(v[0], v[1] + (1 if v[1] >= v[0] else -1), 1 if v[1] >= v[0] else -1))
F = [f for f in F if not (out / f'f{f:04d}.exr').exists()]; print('INFO left', len(F), flush=True)
if F:
    card.take_lock(); bpy.ops.wm.open_mainfile(filepath=str(WORK / 'pack/film.blend'), load_ui=False)
    os.environ['HOLD'] = '250'; sys.argv = ['farm', '--', str(out), ','.join(map(str, F[:4])), '1920', '200', '.03']
    exec(compile((ROOT / 'src/farm.py').read_text(encoding='utf8'), 'farm.py', 'exec'), {'__name__': '__main__'})
