"""Rented render machines on Runpod for this film. Nothing here prints the key, and the key never leaves this PC.
python tools/farm.py up COUNT "GPU ID" MINUTES     create xmas-1.. Each deletes itself after MINUTES, and Runpod stops it 10 minutes later.
python tools/farm.py pods | wait | sync | sh "COMMAND" [NAME] | pull REMOTE_DIR | spend | down [NAME]
python tools/farm.py guard DOLLARS     run in the background: deletes everything of ours when the total spend of the film reaches DOLLARS
Spend = price per hour from the pod details times running time, kept in work/rp_ledger.json."""
import sys, json, time, subprocess, os, io, tarfile, urllib.request, urllib.error, datetime as dt, concurrent.futures as cf
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; KEYF = ROOT / 'work/farm_key'; BIN = 'C:/Windows/System32/OpenSSH/'; LEDGER = ROOT / 'work/rp_ledger.json'; ME = 'xmas-'
KEY = Path((ROOT / 'work/rp_key_path.txt').read_text().strip())
URL = 'https://download.blender.org/release/Blender5.3/blender-5.3.1-linux-x64.tar.xz'; SHA = '32949925325bb85ee4273ea4c05841aa7abad81c5549c1543409f6824bc182fe'
def rest(method, path, body=None):
    k = KEY.read_text().strip(); r = urllib.request.Request('https://api.runpod.io/v2' + path, json.dumps(body).encode() if body is not None else None, {'Content-Type': 'application/json', 'Authorization': 'Bearer ' + k, 'User-Agent': 'render-helper/1.0'}, method=method)
    try: t = urllib.request.urlopen(r, timeout=60).read(); return json.loads(t) if t else {}
    except urllib.error.HTTPError as e: return {'error': (f'{e.code} ' + e.read().decode(errors='ignore')[:500]).replace(k, '[key]')}
    except Exception as e: return {'error': str(e).replace(k, '[key]')}
def pods():
    r = rest('GET', '/pods'); L = r if isinstance(r, list) else next((v for v in r.values() if isinstance(v, list)), None)
    if L is None: raise SystemExit('pods: ' + json.dumps(r)[:700])
    return L
def mine(): return sorted((p for p in pods() if str(p.get('name', '')).startswith(ME)), key=lambda p: p['name'])
def ledger(fn=None):
    d = json.loads(LEDGER.read_text()) if LEDGER.exists() else {}
    if fn: fn(d); t = LEDGER.with_suffix('.tmp'); t.write_text(json.dumps(d, indent=1)); os.replace(t, LEDGER)
    return d
def spend(): n = time.time(); return sum(q['price'] * ((q.get('gone') or n) - q['start']) / 3600 for q in ledger().values())
def opts(): return ['-i', str(KEYF), '-o', 'StrictHostKeyChecking=no', '-o', 'UserKnownHostsFile=' + str(ROOT / 'work/farm_hosts'), '-o', 'LogLevel=ERROR', '-o', 'ConnectTimeout=15', '-o', 'ServerAliveInterval=20', '-o', 'BatchMode=yes']
def find(o, keys):
    """First value with one of these names anywhere in the answer."""
    if isinstance(o, dict):
        for k in keys:
            if o.get(k) not in (None, '', []): return o[k]
    for v in (o.values() if isinstance(o, dict) else o if isinstance(o, list) else ()):
        if isinstance(v, (dict, list)) and (r := find(v, keys)) not in (None, '', []): return r
def addr(p):
    """Address and port for ssh, remembered in work/farm_addr.json because Runpod sometimes leaves it out for a moment."""
    c = ROOT / 'work/farm_addr.json'; d = json.loads(c.read_text()) if c.exists() else {}
    if p['id'] in d: return d[p['id']]
    q = rest('GET', '/pods/' + p['id']); ip = find(q, ('publicIp', 'ip')); pm = find(q, ('portMappings',)); port = pm.get('22') if isinstance(pm, dict) else None
    for x in (find(q, ('ports',)) or []) if not port else []:
        if isinstance(x, dict) and (x.get('privatePort') or x.get('private') or x.get('containerPort')) in (22, '22'): port = x.get('publicPort') or x.get('public') or x.get('hostPort'); ip = x.get('ip') or ip
    z = (q.get('ssh') or {}).get('direct') or {}; ip, port = z.get('host') or z.get('ip') or ip, z.get('port') or port
    if ip and port: d[p['id']] = [ip, port]; c.write_text(json.dumps(d)); return d[p['id']]
def ssh(a, cmd, timeout=900, **kw): return subprocess.run([BIN + 'ssh.exe', *opts(), '-p', str(a[1]), f'root@{a[0]}', cmd], capture_output=True, timeout=timeout, **kw)
def up(count, gpu, minutes, cloud='SECURE'):
    if not KEYF.exists(): subprocess.run([BIN + 'ssh-keygen.exe', '-q', '-t', 'ed25519', '-N', '', '-C', 'film', '-f', str(KEYF)], check=True)
    pub = Path(str(KEYF) + '.pub').read_text().strip(); have = {p['name'] for p in mine()}; names = [n for n in (f'{ME}{i}' for i in range(1, 30)) if n not in have][:count]
    start = ('export DEBIAN_FRONTEND=noninteractive; (apt-get update && apt-get install -y openssh-server xz-utils wget libxi6 libxxf86vm1 libxfixes3 libxrender1 libgl1 libegl1 libxkbcommon0 libsm6 libice6 libgomp1) > /root/setup.log 2>&1; '
             'mkdir -p /root/.ssh /run/sshd /job/work/log; echo "$PUBLIC_KEY" > /root/.ssh/authorized_keys; chmod 700 /root/.ssh; chmod 600 /root/.ssh/authorized_keys; /usr/sbin/sshd; '
             f'(cd /job && wget -q {URL} -O b.tar.xz && echo "{SHA}  b.tar.xz" | sha256sum -c && tar xf b.tar.xz && rm b.tar.xz && mv blender-5.3.1-linux-x64 blender && touch blender_ok) >> /root/setup.log 2>&1 & sleep {minutes * 60}; exit 0')
    for n in names:
        stop = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=minutes + 10)).strftime('%Y-%m-%dT%H:%M:%SZ')
        r = rest('POST', '/pods', dict(name=n, image='ubuntu:24.04', gpu=dict(id=gpu, count=1, minRamPerGpu=int(os.environ.get('RAM', 40)), minVcpuCountPerGpu=int(os.environ.get('CPU', 8))), cloud=cloud, disk=30, ports=['22/tcp'], env=dict(PUBLIC_KEY=pub, NVIDIA_DRIVER_CAPABILITIES='all'), cmd=['bash', '-c', start], startSsh=True, startJupyter=False, stopAt=stop, restarts=dict(policy='NEVER', terminateOnExit=True)))
        if r.get('error') or not find(r, ('id',)): print(n, 'NOT CREATED', json.dumps(r)[:500]); continue
        i = r.get('id') or find(r, ('id',)); price = find(r, ('cost', 'costPerHr')); print(n, i, r.get('status') or find(r, ('desiredStatus',)), 'price per hour', price, 'stops by', stop, 'fields', sorted(r), flush=True)
        ledger(lambda d: d.__setitem__(i, dict(name=n, gpu=gpu, price=float(price) if isinstance(price, (int, float, str)) else 1.5, start=time.time())))
def wait(limit=600):
    t = time.time()
    while time.time() - t < limit:
        P = mine(); ok = {}
        for p in P:
            a = addr(p); r = ssh(a, 'test -f /job/blender_ok && nvidia-smi --query-gpu=name,driver_version --format=csv,noheader; nproc', 40) if a else None; ok[p['name']] = bool(r) and r.stdout.decode().replace('\n', ' ') if r and r.returncode == 0 and b',' in r.stdout else False
        print(round(time.time() - t), 's', ok, flush=True)
        if P and all(ok.values()): return
        time.sleep(8)
def each(fn, name=None):
    P = [p for p in mine() if name in (None, p['name']) and addr(p)]      # a machine without an address is still starting
    def one(q):
        try: return q[1]['name'], fn(q[0], len(P), addr(q[1]))
        except subprocess.SubprocessError as e: print('NO ANSWER', q[1]['name'], type(e).__name__, flush=True); return q[1]['name'], None
    with cf.ThreadPoolExecutor(8) as ex: return list(ex.map(one, enumerate(P)))
def sync(name=None):
    """Sends src, tools for the machine, letters, the land cache, the HDRI and the textures that are used. Only this film's files. Small after the first time."""
    b = io.BytesIO(); full = ROOT / 'work/farm_full.json'
    def tar(files):
        b = io.BytesIO()
        with tarfile.open(fileobj=b, mode='w:gz', compresslevel=3) as t:
            for f in files: t.add(f, f.relative_to(ROOT).as_posix())
        return b.getvalue()
    small = [*(ROOT / 'src').glob('*.py'), ROOT / 'tools/remote.sh', *(ROOT / 'work/glyph').glob('*.npz'), *(q for q in [ROOT / 'work/place.npz'] if q.exists())]; big = [ROOT / 'assets/hdri/studio_small_09.hdr', *(ROOT / 'assets/tex').glob('*.jpg'), *(q for q in [ROOT / 'work/optix.tgz'] if q.exists())]      # optix.tgz: compiled shaders of the first RTX 4090
    def f(i, n, a):
        need = ssh(a, 'test -f /job/assets_ok', 25).returncode; r = ssh(a, 'mkdir -p /job && cd /job && tar xzf - && chmod +x tools/remote.sh' + (' && (test -f work/optix.tgz && [ ! -d /var/tmp/OptixCache_root ] && tar xzf work/optix.tgz -C /var/tmp; touch assets_ok)' if need else ''), input=tar(small[:-1] + (big if need else []))); return r.returncode, r.stderr.decode()[-200:]
    return each(f, name)
def pull(d, name=None):
    """Fetch finished files of REMOTE_DIR (for example work/p1) that are not here yet or are newer there."""
    D_ = ROOT / d; D_.mkdir(parents=True, exist_ok=True); have = {p.name: p.stat().st_mtime for p in D_.glob('*.*')}
    def f(i, n, a):
        t = D_ / f'_{i}.tar'
        try:
            L = [x.split() for x in ssh(a, f"cd /job/{d} 2>/dev/null && find . -maxdepth 1 -type f ! -name 'tmp_*' -printf '%f %T@\\n'", 40).stdout.decode().splitlines()]; L = [x for x, m in L if have.get(x, 0) + 1 < float(m)][:700]
            if L:
                with open(t, 'wb') as h: subprocess.run([BIN + 'ssh.exe', *opts(), '-p', str(a[1]), f'root@{a[0]}', f'cd /job/{d} && tar cf - ' + ' '.join(L)], stdout=h, timeout=240, check=True)
                with tarfile.open(t) as q: q.extractall(D_, filter='data')
            return len(L)
        except (subprocess.SubprocessError, tarfile.TarError) as e: return type(e).__name__
        finally: t.unlink(missing_ok=True)
    return each(f, name)
def down(name=None):
    for p in mine():
        if name in (None, p['name']):
            r = rest('DELETE', '/pods/' + p['id']); print(p['name'], r.get('error') or 'deleted', flush=True)
            if not r.get('error') and p['id'] in ledger(): ledger(lambda d: d[p['id']].__setitem__('gone', time.time()))
    time.sleep(4); print('left:', [(p['name'], p.get('status')) for p in mine()], 'volumes:', rest('GET', '/network-volumes'), 'spent $%.3f' % spend())
def guard(limit):
    """Also notes pods that ended by themselves."""
    while True:
        try:
            here = {p['id'] for p in mine()}
            for i, q in ledger().items():
                if not q.get('gone') and i not in here and time.time() - q['start'] > 60: ledger(lambda d: d[i].__setitem__('gone', time.time())); print('ended by itself', q['name'], flush=True)
            if not here: print('no pods left, spent $%.3f' % spend(), flush=True); return
            if spend() >= limit: print('LIMIT reached, $%.3f' % spend(), flush=True); down(); continue
        except (Exception, SystemExit) as e: print('guard', e, flush=True)
        time.sleep(20)
if __name__ == '__main__':
    c, a = sys.argv[1], sys.argv[2:]; r = {'up': lambda: up(int(a[0]), a[1], int(a[2]), *a[3:]), 'pods': lambda: json.dumps([{k: v for k, v in p.items() if k not in ('env', 'cmd')} for p in pods()], indent=1), 'wait': wait, 'sync': lambda: sync(*a), 'sh': lambda: '\n'.join(f'{n}: {r.stdout.decode()}{r.stderr.decode()[-600:]}' for n, r in each(lambda i, n, q: ssh(q, a[0], int(os.environ.get('WAIT', 45))), *(a[1:2] or [None])) if r), 'pull': lambda: pull(*a), 'down': lambda: down(*a), 'spend': lambda: '$%.3f' % spend(), 'guard': lambda: guard(float(a[0]))}[c]()
    if r is not None: print(r)
