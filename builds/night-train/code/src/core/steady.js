import { LampPool } from './engine.js';
import { ss } from './geo.js';
/** A LampPool without flicker. The picks for the whole frame are shared out once, and each lamp is scaled by the number of picks it really got, so its brightness never depends on luck. Lamps marked `must` always get a pick, however far away. */
export class SteadyLamps extends LampPool {
  update(i, n, rnd, cam) {
    if (n < 6) return super.update(i, rnd, cam); // warm-up and environment captures
    const K = this.l.length, M = n * K;
    if (i === 0 || !this.tab || this.tab.length !== M) {
      const w = this.src.map(s => s.power * Math.max(s.color.r, s.color.g, s.color.b) / (3 + s.pos.distanceToSquared(cam.pos) * .25)), tot = w.reduce((a, b) => a + b, 0) || 1;
      const e = w.map((x, j) => this.src[j].must ? Math.max(1, x / tot * M) : x / tot * M), keep = e.map(x => ss(.25, .8, x)); const c = e.map((x, j) => keep[j] > 0 ? Math.max(1, Math.floor(x)) : 0); let left = M - c.reduce((a, b) => a + b, 0);
      while (left !== 0) { let b = -1, v = -1e9; for (let j = 0; j < c.length; j++) { if (left < 0 && c[j] < 2) continue; if (left > 0 && !c[j]) continue; const q = left > 0 ? e[j] / c[j] : c[j] / Math.max(e[j], 1e-6); if (q > v) { v = q; b = j; } } if (b < 0) break; const d = Math.sign(left); c[b] += d; left -= d; }
      const list = []; c.forEach((k, j) => { for (let q = 0; q < k; q++) list.push(j); }); let st = Math.max(1, Math.round(list.length * .382)); const g = (a, b) => b ? g(b, a % b) : a; while (g(st, list.length) > 1) st++;
      this.tab = [...Array(M)].map((_, q) => list[q * st % list.length]); this.cnt = c; this.keep = keep; this.len = list.length;
    }
    for (let k = 0; k < K; k++) {
      const j = this.tab[i * K + k], s = this.src[j], p = this.l[k]; const a = rnd(3 + k) * 6.2831853, z = rnd(6 + k) * 2 - 1, q = Math.sqrt(1 - z * z);
      p.position.set(s.pos.x + Math.cos(a) * q * s.radius, s.pos.y + z * s.radius, s.pos.z + Math.sin(a) * q * s.radius); p.color.copy(s.color); p.intensity = s.power * this.keep[j] * n / this.cnt[j];
    }
  }
}
