// What the hills hide. For every direction around the eye it knows how steep the ground rises up to each distance; what stays under that line cannot be seen.
// It only says "hidden" when that is certain: every patch of ground counts with its lowest point, the eye may stand a metre higher and move by STEP before the lines are drawn again.
import { W } from './env.js';
const C = 4, DIRS = 512, FAR = 256, STEP = .7, UP = 1.2, TURN = DIRS / (Math.PI * 2), line = new Float32Array(DIRS * FAR), cs = new Float32Array(DIRS), sn = new Float32Array(DIRS);
for (let d = 0; d < DIRS; d++) { cs[d] = Math.cos(d / TURN); sn[d] = Math.sin(d / TURN); }
let low = null, w = 0, h = 0, ex = 1e9, ey = 0, ez = 1e9;
function lowest() { const k = Math.round(C / W.res); w = Math.floor(W.w / k); h = Math.floor(W.h / k); low = new Float32Array(w * h); for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) { let m = 1e9; for (let b = Math.max(0, j * k - 2); b < Math.min(W.h, j * k + k + 2); b++) for (let a = Math.max(0, i * k - 2); a < Math.min(W.w, i * k + k + 2); a++) m = Math.min(m, W.H[b * W.w + a]); low[j * w + i] = m; } }
export const hills = { on: true, none: false, runs: 0, // none: this picture is drawn without the ground, runs: how often the lines were drawn, for tests
  from(x, y, z) {
    if (Math.abs(x - ex) < STEP * .7 && Math.abs(z - ez) < STEP * .7 && y < ey && y > ey - UP * 2) return; if (!low) lowest(); this.runs++; ex = x; ey = y + UP; ez = z; const [x0, , z0] = W.rect, u = (x - x0) / C, v = (z0 - z) / C;
    for (let d = 0; d < DIRS; d++) { const c = cs[d], s = -sn[d]; let run = -99, o = d * FAR; for (let k = 0; k < FAR; k++, o++) { if (k > 2) { const i = u + c * (k + .5) | 0, j = v + s * (k + .5) | 0; if (i > 0 && j > 0 && i < w && j < h) { const r = low[j * w + i] - ey, q = r / ((k + .5) * C + (r > 0 ? STEP : -STEP)); if (q > run) run = q; } } line[o] = run; } }
  },
  // top: the highest point of the thing, r: how far it reaches from x z
  hide(x, top, z, r) {
    const dx = x - ex, dz = z - ez, d = Math.sqrt(dx * dx + dz * dz), near = d - r - STEP; if (near < 16 || this.none || !this.on) return false; const k = Math.min(FAR - 1, Math.floor(near / C) - 1), t = top - ey, need = t > 0 ? t / near : t / (d + r + STEP), a = Math.atan2(dz, dx) * TURN, half = Math.asin(Math.min(1, (r + STEP) / d)) * TURN;
    for (let b = Math.floor(a - half) - 1, e = Math.ceil(a + half) + 1; b <= e; b++) if (line[(b & DIRS - 1) * FAR + k] <= need) return false; return true;
  } };
