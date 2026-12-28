// What the ear is given of the car's engine. The game's gearbox is made for the physics: its speed falls to idle when the handbrake locks the rear wheels, and a change takes a third of a second.
// A driver would open the clutch and keep the engine turning, and change in a tenth. This follows the game's numbers wherever they are believable and fills in the rest. step() -> { rpm, throttle, gear }.
const clamp = (x, a = 0, b = 1) => x < a ? a : x > b ? b : x, smooth = u => { u = clamp(u); return u * u * (3 - 2 * u); };
export class Heard {
  constructor() { this.rpm = 1000; this.throttle = 0; this.gear = 0; this.free = 0; this.t = 0; this.shift = null; this.ratio = [0, 84, 60, 45, 35, 29, 24]; this.lastGear = 0; this.v = 0; this.stab = 0; this.foot = 0; }
  // g: { rpm, throttle, gear } of the game, kmh, slip 0 to 1 (sideways), brake and handbrake 0 to 1
  // gears: engine turns a minute per km/h in each gear, when the car knows them
  gears(list) { this.ratio = [0, ...list]; this.sure = true; }
  step(dt, g, kmh, slip = 0, handbrake = 0, brake = 0) {
    this.t += dt; const R = g.rpm || 1000, n = g.gear > 0 ? g.gear : 0, k = Math.abs(kmh); this.v += (k - this.v) * Math.min(1, dt * 20); const locked = handbrake > .5 && k > 14 || k > 25 && this.lastGear > 0 && R < .72 * k * this.ratio[this.lastGear] && R < 4500 && brake < .5 && slip > .12;
    this.free = clamp(this.free + (locked ? dt / .06 : -dt / .16)); let foot = clamp(g.throttle || 0), want = clamp(R, 950, 9050); if (R < 1150 && foot < .05) want = 1000 + 13 * Math.sin(this.t * 1.9) + 9 * Math.sin(this.t * 4.7 + 1);
    // learn what each gear does to the speed, only while the wheels roll
    if (!this.sure && n && k > 20 && !locked && slip < .1 && !this.shift && foot > .3) { const q = R / k; if (q > this.ratio[n] * .8 && q < this.ratio[n] * 1.25) this.ratio[n] += (q - this.ratio[n]) * dt * .5; }
    if (this.free > 0) { // clutch open in the slide: revs breathe with the angle of the car and with short stabs of the pedal
      this.stab -= dt; if (this.stab < -.34 - .2 * Math.sin(this.t * 3.1)) this.stab = .2 + .08 * Math.sin(this.t * 7.7); const push = this.stab > 0 ? .8 : .3, f = Math.max(foot, clamp(.2 + slip * .9) * push * (locked || slip > .2 ? 1 : 0)), goal = 3600 + 4300 * f, m = this.freeRpm = this.freeRpm === undefined || this.free < .1 ? this.rpm : this.freeRpm + clamp((goal - this.freeRpm) * 7, -5200, 9500) * dt; want += (m - want) * this.free; foot += (f - foot) * this.free;
    } else this.freeRpm = undefined;
    // gear: only real changes are told, not the box hunting under locked wheels
    if (n && n !== this.lastGear && this.free < .3) { if (this.lastGear && k > 8) this.shift = { t: 0, from: this.rpm, up: n > this.lastGear, to: n }; this.lastGear = n; }
    const s = this.shift; if (s) { s.t += dt; const L = s.up ? .11 : .2, goal = clamp(Math.max(k * this.ratio[s.to], 1000), 1000, 8900); if (s.t < L + .2) { const u = smooth((s.t - (s.up ? .008 : 0)) / L), back = smooth((s.t - L) / .2), x = s.from + (goal - s.from) * u; want = x + (want - x) * back; if (!s.up) foot = Math.max(foot, .5 * Math.sin(Math.PI * clamp(s.t / .26))); } else this.shift = null; if (this.shift && s.up && s.t < .16) foot = Math.max(foot, this.foot); }
    const fast = s ? 1 : 1 - Math.exp(-dt / .022), d = (want - this.rpm) * fast; this.rpm += s ? d : clamp(d, -14000 * dt, 16000 * dt); this.foot += clamp(foot - this.foot, -dt / .13, dt / .09); this.throttle += (this.foot - this.throttle) * (1 - Math.exp(-dt / .015)); this.gear = this.lastGear || 1; return this;
  }
}
