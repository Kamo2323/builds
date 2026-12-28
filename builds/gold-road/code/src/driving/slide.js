// The drift as a state of its own. Space and a steering key start it, then it stays on until the player ends it or the road runs straight. Why and how it was measured: docs/driving.md, chapter "Drifts that hold"
// Two things are set apart: where the car GOES (it follows the bend of the road at any speed the bend allows, the keys move it over the road) and where the nose POINTS (a wished angle on top of that).
// Signs as in index.js: left is plus. dir: 1 the nose points left of the way (a left bend), -1 right, 0 no drift.
import { clamp, near, mix, smooth } from '../core/springs.js';
// How strong the drift is, one number. 1: the version of 26 December, 22:00 ("a little bit too easy and too strong"), .7: 30 % less of all that LESS names. .55: the one he drove for five minutes and chose. In the page ?drift=.85 tries another one
export const LEVEL = .55;
const FULL = {
  angle: [.47, .63, .28], quick: .07, turn: 11, rate: 2.7,        // radians without a key, key into the bend, key out of it; half time of a change; most turning force; how fast the nose may swing over the way
  follow: 1, guard: 1, bend: 1 / 300,                             // how much of the road's bend the car follows without the key into it (the rest carries it outwards); how hard it is kept off the outer railing then; 1/m a road must bend to hold a drift without a key
  side: 17, most: 25, over: 3.4, catch: 14, scrub: 15,            // m/s² a bend may ask for before speed goes, and the most at all; m/s across the road by key, and the most force for that; most lost when the bend is too tight for the speed
  boost: [3.2, .5, 1.2],                                          // the push at the end of a held drift: m/s², s after a short and after a long one
}, LESS = {
  angle: [.34, .46, .2], quick: .09, turn: 8.5, rate: 2.1,
  follow: .7, guard: .5, bend: 1 / 170,
  side: 14.5, most: 19, over: 2.7, catch: 11, scrub: 10.5,
  boost: [2.2, .5, 1.2],
};
export const SLIDE = {
  from: 7, least: 5,                                              // m/s: slowest start, and where it ends
  buffer: .22,                                                    // s: Space and the key need not come together
  line: .32, see: .12, edge: .7,                                  // s until the speed across is reached, s it looks ahead for the room, metres a corner of the car keeps from the edge of the road
  gain: [3.4, 60], coast: 2.2, brake: 14, pull: 9,                // m/s² gas gives and the speed (m/s) it fades to; lost without gas; with S; with Space held and no gas
  straight: 1 / 300, idle: .26, lift: .34, out: [.3, .65], end: .47, again: .18, hang: .2, // 1/m that is no bend any more; s without a key on a straight, without gas and key, with the key out (straight road, in the bend), to straighten; the key into it this long picks it up again on a straight; the other key this long after the car is straight swings it over for a bend further on
};
export function strength(level) { const t = (1 - level) / .3, at = (a, b) => a + (b - a) * t; for (const k in FULL) SLIDE[k] = Array.isArray(FULL[k]) ? FULL[k].map((a, i) => at(a, LESS[k][i])) : at(FULL[k], LESS[k]); SLIDE.level = level; }
{ const q = +new URLSearchParams(globalThis.location?.search || '').get('drift'); strength(q >= .4 && q <= 1.2 ? q : LEVEL); }
export class Slide {
  constructor(road) { this.road = road; this.o = {}; this.clear(); }
  clear() { this.dir = 0; this.t = 0; this.ending = 0; this.space = 9; this.key = 0; this.keyT = 9; this.was = false; this.idle = this.lift = this.out = this.wrong = this.into = 0; this.hang = 0; this.let = false; this.ang = 0; this.side = 0; this.along = 0; this.k = 0; this.push = 0; this.boost = 0; this.on = 0; this.aim = 0; this.across = 0; this.want = 0; this.fresh = true; this.fits = false; }
  get live() { return this.dir !== 0; }
  get level() { return SLIDE.level; }
  begin(dir, chain) { if (!chain) { this.t = 0; this.side = 0; this.along = 0; } this.dir = dir; this.fresh = true; this.ending = 0; this.idle = this.lift = this.out = this.wrong = this.into = this.hang = 0; this.ang = chain ? 0 : Math.max(0, this.ang * .5); this.boost = 0; }
  // Before the tyres. hand: -1 to 1, + left. nose: angle left of the way. path: how fast the way turns. Gives on (0 to 1), aim (angle), push (m/s² to the left of the way), run (m/s² along it)
  step(h, { hand, space, gas, stop, go, fast, nose, path, ground, vx, vz, fwd }) {
    const S = SLIDE, r = this.road, o = this.o, key = Math.abs(hand) > .1 ? Math.sign(hand) : 0, much = smooth((Math.abs(hand) - .08) / .5); this.space = space && !this.was ? 0 : this.space + h; this.was = space; if (key) { this.key = key; this.keyT = 0; } else this.keyT += h;
    // --- the road under the car and ahead: bend (1/m, + left as the car goes), place left of the middle, speed across it
    let k = 0, far = 0, next = 0, other = 0, later = 0, e = 0, de = 0, half = 9, free = 9; this.fits = false;
    if (r && r.off < 9 && fast > 3) { r.at(r.s, o); const c = (vx * o.tx + vz * o.tz) / fast, d = c < 0 ? -1 : 1; if (Math.abs(c) > .45) { this.fits = true; e = -r.side * d; de = (vx * o.tz - vz * o.tx) * d; half = o.w / 2 - S.edge; free = o.w / 2 - .3 - e * this.dir; const at = s => r.bend(r.s + d * s) * d; k = at(fast * .16); k /= clamp(1 - k * e, .7, 1.4); for (let i = 1; i <= 6; i++) { const q = at(fast * i * .2); if (Math.abs(q) > Math.abs(far)) far = q; if (i === 4) next = q; if (i < 6 && q * this.dir < other) other = q * this.dir; } if (this.dir && key === -this.dir) for (let m = fast; m < 130; m += 14) later = Math.min(later, at(m) * this.dir); } }
    if (space && fast < 12 && key) this.fits = false;      // slow, with Space held: a turn on the spot, not along the road
    // --- start: with the key that is down, or the one that comes within a moment. None: the side the road bends to, or the key let go just before
    if (ground > .4 && go > S.from) { let want = 0; if (this.space < S.buffer && key) want = key; else if (this.space >= .1 && this.space < S.buffer && !this.dir) want = Math.abs(next) > 1 / 200 ? Math.sign(next) : this.keyT < .3 ? this.key : 0; if (want && (want !== this.dir || this.ending)) this.begin(want, this.dir && want !== this.dir && !this.ending); if (want) this.space = 9; }
    if (!this.dir) { this.on = near(this.on, 0, .05, h); this.ang = near(this.ang, 0, .1, h); this.side = near(this.side, 0, .06, h); this.along = near(this.along, 0, .06, h); this.boost = Math.max(0, this.boost - h); this.push = this.side; this.run = this.along + (this.boost > 0 && gas > .1 ? S.boost[0] * smooth(this.boost / .3) : 0); if (stop > .05) this.boost = 0; return this; }
    const dir = this.dir, into = key === dir, out = key === -dir, bends = this.fits ? k * dir > S.bend || next * dir > S.bend || this.t < 1.2 && far * dir > S.bend : false; this.t += h; this.on = near(this.on, 1, .045, h);
    // --- the ends: a straight road and no key into it, no gas and no key, the key the other way for a while, too slow, turned round
    this.idle = !into && !bends ? this.idle + h : 0; this.lift = (gas < .1 || stop > .05) && !into ? this.lift + h : 0; this.into = into ? this.into + h : 0; this.out = out && Math.abs(hand) > .35 ? this.out + h : 0; this.wrong = this.fits && k * dir < -1 / 250 ? this.wrong + h : 0;
    if (out && this.out > .1 && this.fits && this.t > .4 && (next * dir < -1 / 250 || k * dir < S.straight && Math.min(other, k * dir) < -S.straight)) { this.begin(-dir, true); return this.step(h, { hand, space, gas, stop, go, fast, nose, path, ground, vx, vz, fwd }); }      // the next bend goes the other way: swing over instead of ending
    if (!this.ending && (this.idle > S.idle || this.lift > S.lift || this.out > (bends ? S.out[1] : S.out[0]) || this.wrong > .35) || go < S.least || Math.abs(nose) > 1.25) { if (!this.ending) this.let = this.lift > S.lift; this.ending ||= h; } if (this.ending) this.ending = (into && (bends || this.into > S.again) || this.let && bends && !out && gas > .1 && stop < .05 && this.ending < .25) && this.wrong < .35 && go > S.from && Math.abs(nose) < 1 && Math.abs(nose) > .1 ? 0 : this.ending + h;      // the key into it again, or in a bend the gas after a short lift: it goes on. A short tap that only keeps the car straight does not
    const last = this.ending ? 1 - smooth(this.ending / S.end) : 1; if (this.ending && (Math.abs(nose) < .07 && this.ending > .15 || this.ending > S.end + .35)) { const long = clamp((this.t - .9) / 2.4, 0, 1); if (out && !bends && later < -S.straight && gas > .1 && go > S.from) { if ((this.hang += h) > S.hang) { this.begin(-dir, true); return this.step(h, { hand, space, gas, stop, go, fast, nose, path, ground, vx, vz, fwd }); } } else { this.boost = this.t > .9 && gas > .1 && !stop ? mix(S.boost[1], S.boost[2], long) : 0; this.dir = 0; this.ending = 0; return this; } }
    // --- the nose
    const most = Math.max(.12, Math.asin(clamp((free - .72) / 2.6, 0, 1)));      // close to the railing on that side the nose would swing into it: less angle until there is room
    const goal = Math.min(most, mix(S.angle[0], S.angle[into ? 1 : out ? 2 : 0], much) * mix(1, .74, clamp((fast - 24) / 32, 0, 1))) * last; this.ang = near(this.ang, goal, S.quick, h); this.aim = dir * this.ang;
    // The nose stands out to the side it points to, the tail to the other one: the deeper the angle, the less room
    const sn = Math.sin(Math.min(1.2, Math.max(Math.abs(nose), this.ang, goal))), cs = Math.sqrt(1 - sn * sn), front = Math.max(.5, half - 2.5 * sn - .72 * cs), rear = Math.max(.5, half - 1.8 * sn - .88 * cs), left = dir > 0 ? front : rear, right = dir > 0 ? rear : front;
    // --- the way: the bend itself, and on top the speed across the road the key asks for, less and less towards the edge
    let want; if (this.fits) { this.across = near(this.across, key * much * S.over, .07, h); const then = e + de * S.see, soft = x => into || x < 0 ? x : x * S.guard, across = clamp(this.across, dir > 0 ? soft((-right - then) / S.line) : (-right - then) / S.line, dir > 0 ? (left - then) / S.line : -soft((then - left) / S.line)), follow = into ? mix(S.follow, 1, much) : S.follow; want = clamp(fast * fast * k * (k * dir > 0 ? follow : 1), -S.most, S.most) + clamp((across - de) / S.line, -S.catch, S.catch); } else want = dir * mix(8, 13, into ? 1 : .3) * S.most / 25 * last; want = clamp(want, -S.most - 3, S.most + 3);
    // --- the speed: what the tightest place of the next second allows
    const may = Math.sqrt(S.side / Math.max(Math.abs(far), 1e-4)), over = fast - may; let a = stop > .05 ? -S.brake * stop : space && gas < .1 ? -S.pull : gas > .1 ? S.gain[0] * gas * clamp(1 - fast / S.gain[1], .1, 1) : -S.coast; if (this.fits && over > -2) a = Math.min(a, -clamp(over * 1.7, -3, S.scrub));
    // what the tyres already do is measured, only the rest is added
    if (ground > .4) { const w = 1 - Math.exp(-13 * h), is = clamp(path * fast, -34, 34); this.side = clamp(this.side + (this.fresh ? 0 : want - this.want) + (want - is) * w, -24, 24); this.want = want; this.fresh = false; this.along = clamp(this.along + (a - clamp(fwd, -20, 20)) * w, -13, 9); } this.push = this.side; this.run = this.along; return this;
  }
}
