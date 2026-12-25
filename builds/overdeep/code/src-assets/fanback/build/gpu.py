# usage: python gpu.py <seconds, not used> <command...>   runs the command and stops it after 110 s, so a check never holds the graphics card for long
import sys,subprocess
q=subprocess.Popen(sys.argv[2:])
try: r=q.wait(110)
except subprocess.TimeoutExpired: q.kill(); r=4; print('stopped after 110 s')
sys.exit(r)
