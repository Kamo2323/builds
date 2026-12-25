"""One render at a time: a lock file in work/ keeps two scripts of this project off the graphics card at once."""
from core import *
import time
LOCK = WORK / 'gpu.lock'; HOLD = float(os.environ.get('HOLD', 240))      # seconds one piece of a render may take
def alive(pid):
    if os.name != 'nt': return Path(f'/proc/{pid}').exists()
    import subprocess; return f'"{pid}"' in subprocess.run(['tasklist', '/fi', f'PID eq {pid}', '/fo', 'csv', '/nh'], capture_output=True, text=True).stdout
def mine(): return f'zenith-city-film | {time.strftime("%Y-%m-%dT%H:%M:%S")} | pid {os.getpid()}\n'
def take_lock():
    """Wait until nobody living holds the card, then write our line. Only one line may be in the file."""
    n = 0
    while True:
        try: fd = os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY); os.write(fd, mine().encode()); os.close(fd); return
        except FileExistsError: pass
        try: q = LOCK.read_text(errors='ignore').rsplit('pid', 1)[-1].strip().split()
        except OSError: continue
        if q and q[0].isdigit() and not alive(q[0]): LOCK.unlink(missing_ok=True); continue
        if n % 6 == 0: print('INFO waiting for the card, held by', q[:1], flush=True)
        n += 1; time.sleep(5)
def drop_lock():
    try:
        if LOCK.read_text(errors='ignore').rsplit('pid', 1)[-1].split()[:1] == [str(os.getpid())]: LOCK.unlink()
    except OSError: pass
import atexit; atexit.register(drop_lock)
