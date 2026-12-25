// The whole opening move, 0 to 7.5 s, in train coordinates: rail top y=0, first coach front z=0, travelling toward +z.
// The camera first stands on the ground (so it slides toward -z at train speed), then is swept along by the train and flies in through the open window.
import { windowIn, FLOOR, T, shift, emberFlight } from './path.js';
import { V, lerp, clamp, ss } from './core/geo.js';
export const OPEN = 4, WINX = 1.72; // which window is open, x of the coach side
export const SPEED = 26, PASS = 4.5, NOSE = 23.85; // train speed m/s, when the plough passes the lens, plough front z
/** Where the ground patch that starts under the lens is at time t. */
export const landZ = t => NOSE + (PASS - t) * SPEED;
/** How hard the ground shakes: 0 to 1, peaking as the engine passes. */
export const quake = t => t < PASS + .12 ? .015 + .985 * Math.pow(clamp((t + .2) / (PASS + .32)), 5.2) : Math.max(.13 * (1 - ss(6.3, 7.0, t)), Math.exp(-(t - PASS - .12) * 3.1));

const keyed = (...K) => { const n = K.length, d = i => (K[i + 1][1] - K[i][1]) / (K[i + 1][0] - K[i][0]); const m = K.map((k, i) => { if (k[2] != null) return k[2]; if (i === 0 || i === n - 1) return 0; const a = d(i - 1), b = d(i); return a * b <= 0 ? 0 : 2 * a * b / (a + b); });
  return t => { if (t <= K[0][0]) return K[0][1]; if (t >= K[n - 1][0]) return K[n - 1][1]; let i = 0; while (t > K[i + 1][0]) i++; const h = K[i + 1][0] - K[i][0], u = (t - K[i][0]) / h, u2 = u * u, u3 = u2 * u; return K[i][1] * (2 * u3 - 3 * u2 + 1) + m[i] * h * (u3 - 2 * u2 + u) + K[i + 1][1] * (3 * u2 - 2 * u3) + m[i + 1] * h * (u3 - u2); }; };

// ground stage: how far along the track the tripod creeps
const creep = keyed([0, .10, -.20], [1.35, -.20], [2.4, -.12], [4.5, .25, 0]);
// after the pass: speed along the train, m/s. It is integrated so the move ends exactly on the shared window point.
const END = windowIn.pos[2], A = PASS + .05;
const slow = keyed([A, -SPEED, 0], [4.85, -23.5], [5.3, -14], [5.8, -9.2], [6.5, -6.6], [7.0, -4.0], [T.window, windowIn.v[2]]);
const N = 3000, DT = (T.window - A) / N; const Z0 = landZ(A) + creep(A); const bump = t => ss(A, A + .5, t) * (1 - ss(6.4, 7.2, t));
const zt = (() => { let s = 0, b = 0; for (let i = 0; i < N; i++) { const t = A + (i + .5) * DT; s += slow(t) * DT; b += bump(t) * DT; } const c = (END - Z0 - s) / b, a = new Float64Array(N + 1); a[0] = Z0; for (let i = 0; i < N; i++) { const t = A + (i + .5) * DT; a[i + 1] = a[i] + (slow(t) + c * bump(t)) * DT; } a.c = c; return a; })();
export const fitted = zt.c; // how much the speed curve had to be nudged, m/s
const zc = t => t <= A ? landZ(t) + creep(t) : t >= T.window ? END + windowIn.v[2] * (t - T.window) : (() => { const f = (t - A) / DT, i = Math.min(N - 1, Math.floor(f)); return lerp(zt[i], zt[i + 1], f - i); })();
const EY = windowIn.pos[1] + FLOOR, P1 = Math.atan2(windowIn.look[1] - windowIn.pos[1], 6);
const X = keyed([0, .858], [1.1, .874], [2.1, 1.12], [3.1, 2.25], [3.9, 3.12], [4.45, 3.36], [5.2, 3.42], [5.9, 3.62], [6.42, 3.56]), x = t => t < 6.42 ? X(t) : 3.56 * (1 - ss(6.42, T.window, t));
const y = keyed([0, .046], [1.1, .060], [2.1, .14], [3.1, .27], [4.2, .40], [4.5, .52], [4.85, .95], [5.3, 1.75], [5.9, 2.60], [6.4, 2.95], [6.95, 2.90], [T.window, EY]);
const yaw = keyed([0, -.083, .004], [1.4, -.076], [2.4, -.052], [3.0, .020], [3.4, .094], [3.8, .170], [4.1, .230], [4.35, .262], [4.75, .52], [5.15, .46], [5.7, .30], [6.25, .35], [6.6, .50], [6.94, .82], [T.window, 0]); // positive looks toward the train
const pitch = keyed([0, .150], [2.4, .155], [3.4, .163], [3.8, .185], [4.1, .216], [4.35, .234], [4.7, .10], [5.1, .055], [5.7, .015], [6.4, -.045], [7.05, -.035], [T.window, P1]);
const roll = keyed([0, .03], [2.2, .0], [4.3, -.018], [4.75, .05], [5.4, .075], [6.3, .07], [6.95, .06], [T.window, 0]);
const fov = keyed([0, 21.5], [1.6, 21.6], [2.6, 22.6], [3.4, 29], [3.8, 36], [4.1, 43], [4.4, 47], [5.0, 61], [5.7, 63], [6.6, 57.5], [T.window, 56]);
const ap = keyed([0, .0023], [1.3, .0032], [2.6, .0045], [6.6, .0045], [T.window, .004]);
const rack = keyed([0, .36], [.4, .46], [2.35, 1, 0]), far = keyed([4.3, 3.2], [4.7, 2.3], [5.3, 5.2], [6.2, 5.0], [6.8, 3.4], [T.window, 3]);
const focus = t => { const d = Math.max(3.2, (PASS - t) * SPEED + 1.4); if (t < 2.35) { const u = 1; // sharp on the train from the first frame
    return 1 / lerp(1 / rack(Math.min(t, .4)), 1 / d, u); } return t < 4.3 ? d : lerp(d, far(t), ss(4.3, 4.5, t)); };
const sh = (t, a, b, c) => .5 * Math.sin(t * a) + .3 * Math.sin(t * b + 1.3) + .2 * Math.sin(t * c + .4);
/** Camera for the whole opening. */
export const windowCam = t => { const q = t < 7.0 ? quake(t) : 0; const p = V(x(t) + q * .020 * sh(t, 47, 71, 93), y(t) + q * .024 * sh(t, 53, 79, 101), zc(t)); const a = yaw(t) + q * .0062 * sh(t, 43, 67, 89), e = pitch(t) + q * .0085 * sh(t, 59, 83, 107);
  return { pos: p, target: p.clone().add(V(-Math.sin(a) * Math.cos(e), Math.sin(e), -Math.cos(a) * Math.cos(e)).multiplyScalar(6)), fov: fov(t), roll: roll(t) + q * .010 * sh(t, 37, 61, 97), focus: focus(t), aperture: ap(t), near: .03, far: 4000 }; };
/** Same path in dining-car coordinates. */
export const windowCamInside = t => shift({ ...windowCam(t), far: 160 }, -FLOOR, 0);
export const CROSS_AT = (() => { for (let t = 6; t < 7.5; t += .001) if (x(t) < WINX + .08) return t; return 7; })();
/** The ember, train coordinates: rides beside the chimney, is torn away as the engine passes, runs back along the coach and dives in ahead of the camera. */
const eX = keyed([4.2, 2.75], [4.8, 2.95], [5.4, 2.70], [5.95, 3.30], [6.35, 3.15, -3.70]), eY = keyed([4.2, 3.55], [4.8, 3.0], [5.4, 2.75], [6.0, 3.10], [6.35, FLOOR + 1.86, -.43]), eZ = keyed([4.3, 23.75, 0], [4.62, 16.5], [5.0, 5.2], [5.5, -3.6], [6.0, -6.85], [6.35, -8.6, -5.27]);
// from 6.35 s on: the same keys as the dining car's own ember (dining-time.js), so the two are one spark as it crosses the sill
const eIn = emberFlight([[6.35, 3.15, 1.86, -8.6], [6.72, 1.78, 1.70, -10.55], [7.0, .72, 1.60, -11.5], [7.3, .10, 1.54, -13.45], [7.72, -.12, 1.60, -16.4]].map(([t, x, y, z]) => ({ t, pos: [x, y + FLOOR, z] })));
export const windowEmber = t => { if (t >= 6.35) return eIn(t); const k = 1 - ss(4.2, 4.8, t), m = (1 - k) * (1 - ss(5.8, 6.35, t)); return V(eX(t) + .2 * Math.sin(t * 3) * k + .05 * Math.sin(t * 9) * m, eY(t) + .15 * Math.sin(t * 4.1) * k + .05 * Math.sin(t * 11) * m, eZ(t)); };
export const windowEmberInside = t => windowEmber(t).add(V(0, -FLOOR, 0));
