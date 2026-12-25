"""Builds the whole soundtrack: python src/audio/build.py (add "fetch" the first time). At most three processes at once."""
import os, subprocess, sys
D = os.path.dirname(os.path.abspath(__file__)); run = lambda f, **e: subprocess.Popen([sys.executable, os.path.join(D, f)], env={**os.environ, **e})
def wait(*P):
    if any([p.wait() for p in P]): sys.exit('stopped: a step failed')
if 'fetch' in sys.argv: wait(run('fetch.py'))
if 'fetch' in sys.argv or not os.path.exists(os.path.join(D, '..', '..', 'work', 'audio', 'index.json')): wait(run('index.py'))
wait(run('sfx.py'), run('music.py', PROCS='2')); wait(run('mix.py')); wait(run('check.py'))
