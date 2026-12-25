"""Shared-GPU courtesy: on the PC, wait for other renderers, then hold cache/gpu.lock while rendering."""
import ctypes, os, subprocess, sys, time, datetime
from pathlib import Path

# only Windows machines wait for other renderers
LOCK = Path(__file__).resolve().parents[1] / "cache" / "gpu.lock"
SHARED = os.name == "nt"
ME = "fall-into-place"


def others_rendering():
    """True if a Blender or headless Chrome render that is not ours is running."""
    ps = ("Get-CimInstance Win32_Process -Filter \"Name='blender.exe' or Name='chrome.exe' or Name='chrome-headless-shell.exe'\" | "
          "ForEach-Object { '{0}|{1}|{2}' -f $_.ProcessId,$_.Name,$_.CommandLine }")
    out = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True, timeout=60).stdout
    hits = []
    for line in out.splitlines():
        if "|" not in line:
            continue
        pid, name, cmd = line.split("|", 2)
        if str(LOCK.parents[1]).lower() in cmd.lower():
            continue
        if name.startswith("blender") and " -b" in cmd:
            hits.append((pid, name))
        if name.startswith("chrome") and "--headless" in cmd and "--type=" not in cmd and ("screenshot" in cmd or "gpu" in cmd.lower()):
            hits.append((pid, name))
    return hits


def holder():
    try:
        return LOCK.read_text(errors="ignore").strip()
    except FileNotFoundError:
        return None


def acquire(wait=True, poll=30, log=print):
    if not SHARED:
        return True
    while True:
        h = holder()
        o = others_rendering()
        if (h is None or h.startswith(ME)) and not o:
            LOCK.write_text(f"{ME} | {datetime.datetime.now().isoformat(timespec='seconds')} | pid {os.getpid()}\n")
            # keep the PC from sleeping for as long as this render process lives; no power setting changes
            ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001)
            return True
        if not wait:
            log(f"GPU busy: lock={h!r} others={o}")
            return False
        log(f"waiting for GPU: lock={h!r} others={o}")
        time.sleep(poll)


def take_stale():
    """Take the lock over from a holder whose process no longer exists."""
    h = holder()
    if h is None or h.startswith(ME):
        return acquire(wait=False)
    pid = int(h.rsplit("pid", 1)[1].split()[0])
    probe = subprocess.run(["powershell", "-NoProfile", "-Command", f"(Get-Process -Id {pid} -ErrorAction SilentlyContinue).Id"],
                           capture_output=True, text=True, timeout=60).stdout.strip()
    if probe or others_rendering():
        print(f"not stale: {h!r}")
        return False
    print(f"taking over dead holder: {h!r}")
    LOCK.write_text(f"{ME} | {datetime.datetime.now().isoformat(timespec='seconds')} | pid {os.getpid()}\n")
    return True


def release():
    if not SHARED:
        return
    h = holder()
    if h is not None and h.startswith(ME):
        LOCK.unlink()


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    if cmd == "status":
        print("lock:", holder(), "| others:", others_rendering())
    elif cmd == "acquire":
        acquire()
        print("acquired")
    elif cmd == "take-stale":
        take_stale()
    elif cmd == "release":
        release()
        print("released")
