"""Run Blender headless, one instance at a time across all agents working on this film.

usage: python scripts/blender_run.py --owner NAME [--wait-min 90] -- script.py [args...]
"""
import argparse
import ctypes
import json
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BLENDER = os.environ.get("BLENDER", "blender")
LOCK = os.path.join(ROOT, "renders", ".gpu.lock")
PRIORITY = 0x00000020  # normal priority


def alive(pid):
    k = ctypes.windll.kernel32
    h = k.OpenProcess(0x1000, False, pid)
    if not h:
        return False
    code = ctypes.c_ulong()
    k.GetExitCodeProcess(h, ctypes.byref(code))
    k.CloseHandle(h)
    return code.value == 259


def acquire(owner, wait_s):
    os.makedirs(os.path.dirname(LOCK), exist_ok=True)
    deadline = time.time() + wait_s
    told = False
    while True:
        try:
            fd = os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, json.dumps({"pid": os.getpid(), "owner": owner, "t": time.time()}).encode())
            os.close(fd)
            return
        except FileExistsError:
            try:
                info = json.load(open(LOCK))
            except (OSError, ValueError):
                info = None
            if info and not alive(info["pid"]):
                try:
                    os.remove(LOCK)
                except OSError:
                    pass
                continue
            if not told:
                print(f"[blender_run] waiting for GPU held by {info and info.get('owner')}", flush=True)
                told = True
            if time.time() > deadline:
                sys.exit("[blender_run] gave up waiting for the GPU lock")
            time.sleep(5)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--owner", required=True)
    ap.add_argument("--wait-min", type=float, default=90)
    ap.add_argument("rest", nargs=argparse.REMAINDER)
    a = ap.parse_args()
    rest = a.rest[1:] if a.rest and a.rest[0] == "--" else a.rest
    if not rest:
        sys.exit("no script given")
    cmd = [BLENDER, "-b", "--factory-startup", "--python-exit-code", "1", "--python", rest[0], "--"] + rest[1:]
    acquire(a.owner, a.wait_min * 60)
    t0 = time.time()
    try:
        rc = subprocess.call(cmd, cwd=ROOT, creationflags=PRIORITY)
    finally:
        try:
            os.remove(LOCK)
        except OSError:
            pass
    print(f"[blender_run] exit {rc} after {time.time() - t0:.1f} s", flush=True)
    sys.exit(rc)


if __name__ == "__main__":
    main()
