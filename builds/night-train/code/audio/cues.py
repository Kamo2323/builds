"""Every time the sound must hit the picture, in seconds of film time. Change a value here, run `python audio/mix.py`, done.

Rebuild:  python audio/mix.py            everything, about 2 minutes (stems in parallel, then the mix)
          python audio/mix.py sfx.ocean  only the named stems, then the mix
          python audio/check.py tune     loudness, balance, clicks, cue timing, tuning
          node audio/campath.mjs         first, whenever src/windowpath.js has changed
"""
SR = 48000
END = 57.5
BEAT = 0.625                      # 96 beats per minute; a bar of 3/4 is 1.875 s, so every door is a bar line
CUE = dict(
    whistle1=2.55,                # whistle before the engine arrives
    engine_pass=4.52,             # plough level with the lens
    steam=4.60,                   # steam washes over the camera
    camera_run=5.05,              # camera starts racing back along the train
    window=7.00,                  # lens crosses the open window
    dining=7.5, banquet=8.5,      # tableware begins to lift
    greenhouse=15.0, flowers=(16.2, 17.9, 19.6),
    sea=22.5, shark_hush=25.55, shark=26.5,
    library=30.0, peak=34.0, dive=34.45, dive_end=37.0,
    observatory=37.5, sun=38.6, galaxy=41.2,
    outside=45.0, whistle2=50.0, aurora=52.5, fade=56.0,
)
DOORS = ('greenhouse', 'sea', 'library', 'observatory', 'outside')
DOOR_OPEN = 1.55                  # latch sounds this long before the camera reaches the doorway
# The opening follows the picture's real camera path, exported by `node audio/campath.mjs`; it sets the pass and the window crossing.
import json, os
PATH = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'campath.json')))
CUE['engine_pass'] = PATH['pass']; CUE['steam'] = PATH['pass'] + .08
CUE['window'] = next(r[0] - .025 * (PATH['wallx'] - r[1]) / (p[1] - r[1]) for p, r in zip(PATH['cam'], PATH['cam'][1:]) if r[0] > 6 and r[1] < PATH['wallx'])
def bar(b, beat=0.0): return (b * 3 + beat) * BEAT
