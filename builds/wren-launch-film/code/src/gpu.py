"""Wait until the GPU has enough free memory."""
import subprocess
import time


def free_mb():
    out = subprocess.run(["nvidia-smi", "--query-gpu=memory.total,memory.used", "--format=csv,noheader,nounits"],
                         capture_output=True, text=True).stdout.strip().split(",")
    return int(out[0]) - int(out[1])


def wait_for_room(need_mb=1200, every=20, limit_s=3600, label=""):
    waited = 0
    while free_mb() < need_mb and waited < limit_s:
        if waited % 100 == 0:
            print(f"[gpu] waiting for {need_mb} MB free, have {free_mb()} {label}", flush=True)
        time.sleep(every)
        waited += every
    return waited
