"""Frame-time summary of the -EDBench CSV files.

    python tools/bench_report.py out/bench/cold.csv out/bench/warm.csv
"""
import csv
import sys


def pct(values, p):
    s = sorted(values)
    return s[min(len(s) - 1, int(round(p / 100 * (len(s) - 1))))]


def summary(name, rows):
    frame = [float(r["frame_ms"]) for r in rows]
    gpu = [float(r["gpu_ms"]) for r in rows]
    game = [float(r["game_ms"]) for r in rows]
    render = [float(r["render_ms"]) for r in rows]
    over = sum(f > 33.4 for f in frame)
    print(f"{name:16s} {len(rows):5d}  {pct(frame, 50):6.1f} {pct(frame, 95):6.1f} {pct(frame, 99):6.1f} {max(frame):7.1f}"
          f"  {over:4d}   {pct(gpu, 50):5.1f} {pct(gpu, 95):5.1f}  {pct(game, 50):5.1f}  {pct(render, 50):5.1f}")


for path in sys.argv[1:]:
    with open(path, newline="") as f:
        rows = list(csv.DictReader(f))
    print(f"\n{path}")
    print(f"{'section':16s} {'n':>5s}  {'p50':>6s} {'p95':>6s} {'p99':>6s} {'max':>7s}  >33ms   gpu50 gpu95  game  render   (ms)")
    order = []
    for r in rows:
        if r["section"] not in order:
            order.append(r["section"])
    for s in order:
        summary(s, [r for r in rows if r["section"] == s])
    summary("ALL", rows)
