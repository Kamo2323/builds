"""python tools/push.py src/tree.py ...: sends single files to all machines and compares the checksum. Quicker than farm.py sync."""
import sys, hashlib; from pathlib import Path; sys.path.insert(0, str(Path(__file__).parent)); F = sys.argv[1:]; sys.argv = sys.argv[:1]; import farm
def f(i, n, a):
    ok = []
    for p in F:
        b = (farm.ROOT / p).read_bytes()
        for _ in range(3):
            try: r = farm.ssh(a, f'cat > /job/{p}.new && mv /job/{p}.new /job/{p} && md5sum /job/{p}', 15, input=b)
            except Exception as e: continue
            if r.stdout.decode()[:32] == hashlib.md5(b).hexdigest(): ok.append(p); break
    return 'ok' if len(ok) == len(F) else f'MISSING, only {ok}'
print(farm.each(f))
