// Slimmer arms and shoulders on the same bones (the owner: "she needs to be small and cute"). Works on the skin as it is loaded, standing pose, so it fits every skin that comes: mine or the one of docs/head.md.
// blender/her/slim.py is the same sum in Python, the suit is fitted to it. Change both.
const ss = (x, a, b) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
const KEYS = [[-.40, 1], [-.14, .88], [.08, .82], [.30, .82], [.75, .83], [1, .89], [1.30, .90], [1.70, .94], [1.95, 1]];   // place along the arm (0 shoulder, 1 elbow, 2 wrist), share of the thickness that stays
const thick = s => { if (s <= KEYS[0][0]) return 1; for (let i = 1; i < KEYS.length; i++) if (s < KEYS[i][0]) { const [a, x] = KEYS[i - 1], [b, y] = KEYS[i]; return x + (y - x) * ss(s, a, b); } return 1; };
export function slim(position, rig) {
  const J = n => rig.at[rig.names.indexOf(n)], P = position;
  for (const side of ['l', 'r']) {
    const A = J('upperarm_' + side), B = J('lowerarm_' + side), C = J('hand_' + side), seg = (a, b) => { const d = [0, 1, 2].map(i => b[i] - a[i]), l = Math.hypot(...d); return { a, d: d.map(x => x / l), l }; }, one = seg(A, B), two = seg(B, C), sign = Math.sign(A[0]);
    for (let i = 0; i < P.length; i += 3) {
      if (P[i] * sign < .08) continue; const q = [P[i], P[i + 1], P[i + 2]], on = s => { const t = (q[0] - s.a[0]) * s.d[0] + (q[1] - s.a[1]) * s.d[1] + (q[2] - s.a[2]) * s.d[2]; return { t: t / s.l, r: q.map((x, k) => x - s.a[k] - s.d[k] * t) }; }, u = on(one), v = on(two);
      if (v.t > 1) continue; const w = ss(v.t, -.12, .12), s = u.t * (1 - w) + (1 + Math.max(0, v.t)) * w, r = [0, 1, 2].map(k => u.r[k] * (1 - w) + v.r[k] * w), far = Math.hypot(...r), k = (1 - thick(s)) * (1 - ss(far, .060, .085)); for (let c = 0; c < 3; c++) P[i + c] -= r[c] * k;
    }
  }
}
