"""Renders all frames on all rented machines and brings them back while they are made. Finished frames in OUT are kept, so the same command continues after a break.
python tools/render.py OUT W SPP THR PER [FRAMES] [extra film.py arguments]     PER = Blenders on each machine
Every Blender gets one stretch of the film with about the same cost (work/cost.json, seconds per frame of an earlier run). In its stretch it renders every 12th frame first, then every 4th, then the rest.
A Blender that is done takes half of the longest stretch that is left. ONLY="xmas-1 xmas-4" in front limits it to these machines. New machines (names xmas-...) are used as soon as they are ready.
work/q/pause_NAME.txt (NAME = last part of OUT) with frames like 400-600 stops these frames until the file is gone. tools/redo.py deletes frames so that they are made again. work/q/jobs_NAME.json remembers what runs where."""
import os, sys, itertools, json, time, subprocess, concurrent.futures as cf
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); import farm
ROOT = farm.ROOT; out, W, SPP, THR, PER = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4], int(sys.argv[5]); F = sys.argv[6] if len(sys.argv) > 6 else '0-1079'; X = ' '.join(sys.argv[7:]); D_ = ROOT / out; D_.mkdir(parents=True, exist_ok=True)
def frames(s):
    r = []
    for q in s.split(','): a, _, b = q.partition('-'); r += range(int(a), int(b or a) + 1)
    return sorted(set(r))
ALL = frames(F); have = lambda: {int(p.stem) for p in D_.glob('*.exr') if p.stem.isdigit()}
C = {int(k): v for k, v in json.loads((ROOT / 'work/cost.json').read_text()).items()} if (ROOT / 'work/cost.json').exists() else {}; mean = sum(C.values()) / len(C) if C else 1.; cost = lambda f: C.get(f, mean) + .15 * mean
def cut(L, n):
    """n stretches of about equal cost."""
    T_ = sum(map(cost, L)); r = []; cur = []; acc = 0
    for f in L:
        cur.append(f); acc += cost(f)
        if acc >= T_ * (len(r) + 1) / n and len(r) < n - 1: r.append(cur); cur = []
    return [q for q in r + [cur] if q]
def spans(L):
    r = []
    for f in L:
        if r and f == r[-1][1] + 1: r[-1][1] = f
        else: r.append([f, f])
    return ','.join(f'{a}-{b}' for a, b in r)
Q = ROOT / 'work/q'; Q.mkdir(exist_ok=True); NM = Path(out).name; PF = Q / f'pause_{NM}.txt'; JF = Q / f'jobs_{NM}.json'; ONLY = os.environ.get('ONLY', '').split(); J = json.loads(JF.read_text()) if JF.exists() else {}; k = itertools.count(int(time.time()) % 100000 * 10); P = {}; bad = {}; t0 = time.time(); n0 = None
order = lambda L: sorted(L, key=lambda f: (0 if f % 12 == 0 else 1 if f % 4 == 0 else 2, f))
def machines():
    """Rented machines that answer and have Blender. New ones get the source first."""
    try: M = [p for p in farm.mine() if p['name'] not in P and (not ONLY or p['name'] in ONLY)]
    except Exception as e: print('WARN list', e, flush=True); return
    def f(p):
        a = farm.addr(p)
        if not a: return
        try: ok = farm.ssh(a, 'test -f /job/blender_ok && nvidia-smi -L', 30).returncode == 0
        except Exception: return
        if ok: farm.sync(p['name']); print('machine ready', p['name'], flush=True); return p['name'], a
    with cf.ThreadPoolExecutor(8) as ex: P.update(filter(None, ex.map(f, M)))
def go(name, L):
    tag = f'r{next(k)}'; J[tag] = [name, L, time.time()]; JF.write_text(json.dumps(J))
    farm.ssh(P[name], f"cd /job && mkdir -p {out} work/q && (nohup env SLOTS=50 LIMIT=7000 tools/remote.sh {tag} frames={','.join(map(str, order(L)))} w={W} spp={SPP} thr={THR} endfile=work/q/{tag} out={out} {X} > /dev/null 2>&1 &) ; sleep .2", 60); print('start', tag, name, spans(L), flush=True)
def alive(name):
    try: r = farm.ssh(P[name], "ps ax -o args | grep -o 'endfile=work/q/r[0-9]*' | sort -u", 40)
    except Exception: return None
    return None if r.returncode not in (0, 1) else {x.split('/')[-1] for x in r.stdout.decode().split()}
last = 0; J_off = {}
while True:
    if time.time() - last > 40: machines(); last = time.time()
    try: farm.pull(out)
    except Exception as e: print('WARN pull', str(e)[:120], flush=True)
    H = have(); hold = set(frames(PF.read_text().strip())) if PF.exists() and PF.read_text().strip() else set(); left = [f for f in ALL if f not in H]; want = [f for f in left if f not in hold]
    if n0 is None: n0 = len(ALL) - len(left)
    dt = time.time() - t0; n = len(ALL) - len(left) - n0; print(f'{time.strftime("%H:%M:%S")} {len(ALL) - len(left)}/{len(ALL)}  {dt / max(n, 1):.2f} s per frame overall, left {dt / max(n, 1) * len(left) / 60:.1f} min, on hold {len(hold & set(left))}, spent ${farm.spend():.2f}', flush=True)
    if not left: break
    with cf.ThreadPoolExecutor(8) as ex: A = dict(zip(P, ex.map(alive, P)))
    for name in list(P):
        bad[name] = bad.get(name, 0) + 1 if A[name] is None else 0
        if bad[name] >= 5: print('LOST machine', name, flush=True); del P[name]; [J.pop(t) for t in [t for t, j in J.items() if j[0] == name]]
    live = {t for v in A.values() if v for t in v}; run = {}
    for t, j in list(J.items()):
        if j[0] in P and (A.get(j[0]) is None or t in live or time.time() - j[2] < 25):
            r = [f for f in j[1] if f not in H]
            if hold & set(r): farm.ssh(P[j[0]], f"pkill -f endfile=work/q/{t}'( |$)'; true", 40); print('paused', t, flush=True); J.pop(t); continue
            run[t] = r
    covered = {f for L in run.values() for f in L}; loose = [f for f in want if f not in covered]; free = [n for i in range(PER) for n in P if PER - sum(1 for t in run if J[t][0] == n) > i]; new = []
    if loose and free:
        parts = cut(loose, min(len(free), max(1, len(loose) // 6))); new = list(zip(free, parts)); free = free[len(parts):]
    for name in free:
        t = max(run, key=lambda t: sum(map(cost, run[t])), default=None)
        if t is None or len(run[t]) < 12 or sum(map(cost, run[t])) < float(os.environ.get('MINSPLIT', 150)): break
        c = cut(run[t], 2)
        if len(c) < 2: break
        J[t][1] = run[t] = c[0]; J_off.setdefault(t, set()).update(c[1]); farm.ssh(P[J[t][0]], f"echo {' '.join(map(str, sorted(J_off[t])))} > /job/work/q/{t}.n && mv /job/work/q/{t}.n /job/work/q/{t}", 40); new.append((name, c[1]))
    if new:
        with cf.ThreadPoolExecutor(8) as ex: list(ex.map(lambda q: go(*q), new))
    time.sleep(8)
print('DONE', round(time.time() - t0), 's')
