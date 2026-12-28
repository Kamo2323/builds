// What the drive does to the picture: the setting of the core's one camera in the car, a look into the bend, a light tremble with speed, and the number at the lower right.
import { VIEWS } from '../core/index.js'; import { Spring, clamp, near, smooth } from '../core/springs.js'; import { Quaternion } from 'three'; import { L } from '../shared/level.js';
// Measured from the three Forza Horizon pictures he sent (docs/driving.md, chapter camera): straight behind the car, over its roof, always at the same height and distance. Only the lens opens with speed
export const VIEW = { tail: 4, tailFast: 4, fov: 52, fovFast: 59, eye: 1.85, eyeBend: 1.85, side: 0, flank: 0, pitch: -5, fast: 210 / 3.6, time: .8 };
export function view(core, v, { camera = null, page = true } = {}) {
  Object.assign(VIEWS.car, VIEW); const into = new Spring(0), tilt = new Spring(0), turn = new Quaternion(), S = { on: 1, tremble: 0, speed: 0 }; let t = 0, el = null, digits = null, told = '', seen = null;
  if (page && globalThis.document) { const css = document.createElement('style'); css.textContent = '#gr-speed{position:fixed;right:4.2vh;bottom:3.4vh;color:#fff;font:300 5.4vh/1 "Segoe UI",system-ui,sans-serif;font-variant-numeric:tabular-nums;letter-spacing:-.02em;text-shadow:0 .1vh .7vh #0007;pointer-events:none;opacity:0;transition:opacity .5s}#gr-speed i{font-style:normal;font-size:.42em;font-weight:400;letter-spacing:0;margin-left:.28em;opacity:.9}'; document.head.append(css); el = document.createElement('div'); el.id = 'gr-speed'; digits = el.appendChild(document.createElement('span')); el.appendChild(document.createElement('i')).textContent = 'km/h'; document.body.append(el); }
  core.on('frame', dt => {
    const cam = core.camera, c = camera || cam.camera, on = core.player.state === 'drive' && cam.mode === 'car', sp = Math.abs(v.speed), w = v.thing.velocity, over = sp > 3 ? Math.hypot(w.x, w.z) : sp; S.speed = near(S.speed, over, .05, dt || 1e-6);      // the number is the way over the road: along the nose alone a drift at 97 km/h read 76
    if (digits) { const show = on && !core.paused; if (show !== seen) { seen = show; el.style.opacity = show ? 1 : 0; } const n = String(Math.round(S.speed * 3.6)); if (n !== told) digits.textContent = told = n; }
    if (!cam.enabled) return; t += dt * (L.one && L.slow ? .5 : 1); const k = on ? 1 : 0, free = clamp((cam.idle - .5) / .8, 0, 1);
    // into the bend: a hand's breadth ahead of the car, more the faster the road turns. Not while the mouse looks elsewhere
    const bend = clamp((v.thing.body.GetAngularVelocity().GetY() * .10 + (v.hand || 0) * .035) * smooth((sp - 3) / 9), -.14, .14) * k * (.35 + .65 * free); if (dt > 0) { into.to(bend, .75, dt); tilt.to(clamp(v.g.side * -.0017, -.022, .022) * k, .7, dt); }
    const a = S.on * k * cam.life * (v.air ? .25 : 1) * (.25 * smooth(sp / 25) + .75 * smooth((sp - 14) / 50)); S.tremble = a; const n1 = Math.sin(t * 41.3) * .6 + Math.sin(t * 67.9 + 1.3) * .4, n2 = Math.sin(t * 37.1 + .7) * .55 + Math.sin(t * 73.3) * .45, n3 = Math.sin(t * 23.7 + 2) * .7 + Math.sin(t * 53.9) * .3;
    const y = into.x, r = -tilt.x + n3 * .0011 * a, p = n1 * .0012 * a; if (Math.abs(y) + Math.abs(r) + Math.abs(p) < 1e-6) return; const cy = Math.cos(y / 2), sy = Math.sin(y / 2), q = c.quaternion; turn.set(0, sy, 0, cy); q.premultiply(turn); turn.set(p / 2, 0, r / 2, 1).normalize(); q.multiply(turn); c.position.y += n2 * .0045 * a; c.position.x += n1 * .003 * a; c.updateMatrixWorld?.();
  });
  return S;
}
