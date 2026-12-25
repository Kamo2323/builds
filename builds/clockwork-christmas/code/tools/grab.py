"""Waits until ../gpu.lock is free and takes it in the same moment.  python tools/grab.py LOCKFILE PID [SECONDS]   Exit 0 when taken, 9 when the time is over."""
import sys, time, datetime
p, pid, end = sys.argv[1], sys.argv[2], time.time() + float(sys.argv[3] if len(sys.argv) > 3 else 1800)
while time.time() < end:
    try:
        with open(p, 'x') as f: f.write(f'christmas-clockwork | {datetime.datetime.now():%Y-%m-%dT%H:%M:%S} | pid {pid}\n')
        sys.exit(0)
    except (FileExistsError, PermissionError): time.sleep(.004)
sys.exit(9)
