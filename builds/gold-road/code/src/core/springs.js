// Springs with an exact solution, so they give the same curve at any frame rate. Maths after "The Spring-Roll-Call" by Daniel Holden.
const LN2 = Math.LN2;
export const clamp = (x, a, b) => x < a ? a : x > b ? b : x;
export const mix = (a, b, t) => a + (b - a) * t;
export const smooth = t => (t = clamp(t, 0, 1), t * t * (3 - 2 * t));
export const wrap = a => { a = (a + Math.PI) % (2 * Math.PI); return a < 0 ? a + Math.PI : a - Math.PI; };       // angle into -pi..pi
export const near = (x, goal, half, dt) => half > 0 ? goal + (x - goal) * Math.exp(-LN2 * dt / half) : goal;       // simple fade, half way after `half` seconds
export const turnTo = (x, goal, half, dt) => goal - wrap(goal - x) * Math.exp(-LN2 * dt / half);

// Value with speed. Never overshoots from rest, may be redirected at any moment without a kink.
// `time` is when 95 % of the way is done (that is how the plan names its times: 0.22 s in, 0.30 s out).
export class Spring {
  constructor(x = 0) { this.x = x; this.v = 0; }
  set(x) { this.x = x; this.v = 0; return this; }
  to(goal, time, dt) { const y = 4.744 / time, j0 = this.x - goal, j1 = this.v + j0 * y, e = Math.exp(-y * dt); this.x = goal + e * (j0 + j1 * dt); this.v = e * (this.v - j1 * y * dt); return this.x; }
  toAngle(goal, time, dt) { return this.to(this.x + wrap(goal - this.x), time, dt); }
}
// Springy value for kicks: rings a little (ratio < 1), always comes back to 0.
export class Kick {
  constructor(hertz = 4, ratio = .6) { this.x = 0; this.v = 0; this.w = 2 * Math.PI * hertz; this.r = ratio; }
  hit(v) { this.v += v; }
  step(h, push = 0) { this.v += (push - this.w * this.w * this.x - 2 * this.r * this.w * this.v) * h; this.x += this.v * h; return this.x; }
}
