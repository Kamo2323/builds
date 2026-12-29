// Keeps the game smooth on any computer while somebody plays. From our earlier game OVERDEEP (tested there on two real computers), here for the seven steps of src/shared/level.js. pace.js is the wiring.
// It has two hands and moves only the one that is the limit: the card hand is L.step (0 best to 6), the processor hand is L.cpu (0 to 3).
// It measures three times: from one picture to the next, the game's own work inside the animation callback, and the card's work by the card's own clock (cardClock below).

// Below the floor only when an even 30 has not held there either in each of the last HARD seconds, then one step, and the next one only after as long again. Back up after two seconds in which the card had SPARE ms left. One long picture or one bad second never does it (25 December, 13:26: one 38.8 ms took his Mac from step 2 to 4 and on to 6, and 20 s to come back two steps). "Quicker" in the pause menu takes the floor away: then 60 comes first and the even 30 last.
// COST: what a step costs the card compared to the first, LESS: the same for the processor levels and the processor. Measured with tools/speed/steps.js (docs/speed.md).
// Both lists are only the start: they are corrected with what each change really brought, but never by more than 15 percent down or 30 percent up
export const COST = [1, .87, .8, .68, .63, .55, .47], LESS = [1, .97, .94, .91], START = 3, FLOOR = 2, FLOOR_CPU = 1, HARD = 4, SPARE = 5, TIGHT = .93;
const FIT = .8, CLEAR = .68, SLOW = 1.07; // clear room: the next better level should need under 68 percent, then it is taken after little more than a second
// a level is taken when it should need under 80 percent of the time there is. Too slow is 7 percent over it, or more than 4 percent of the pictures late
export const startFor = (ms, cost = COST) => { if (!ms) return START; const i = cost.findIndex(c => ms * c < 16.7 * FIT); return i < 0 ? cost.length - 1 : i; };
// A chip with time to spare clocks down: at an even 30 a picture seems to need up to 1.6 times as long as it would at 60. So the way back to 60 counts only this share of it, until a try has shown the real one (this.rest)
const REST = .62;
// how full a picture's time may be: 20 percent of 16.7 ms are 3.3, 14 percent of 33.3 are 4.7
const full = T => T < 20 ? FIT : .86;
const mid = l => { const a = Float64Array.from(l).sort(); return a.length ? a[a.length >> 1] : 0; };
const trim = l => { const a = Float64Array.from(l).sort(), n = Math.max(1, a.length - Math.max(1, Math.ceil(a.length * .04))); let s = 0; for (let i = 0; i < n; i++) s += a[i]; return a.length ? s / n : 0; }; // the mean without the few slowest: a new shader or memory cleaning never counts
class Hand {
  constructor(rel, i, floor = rel.length - 1) { this.floor = floor; this.deepAt = -1e9; this.rest = 2000; /* below the floor: when it last came up from there, and how long it stays before the next try */ this.rel = [...rel]; this.first = [...rel]; this.low = .85; this.i = i; this.last = rel.length - 1; this.top = 0; /* the best level that is allowed: "Quicker" in the pause menu */ this.free = true; this.ms = 0; this.reset(); }
  reset() { this.no = 0; this.wait = 6000; this.probe = 45000; this.up = -1e9; this.bad = 0; this.shut = 0; this.shuts = 0; this.was = null; this.from = this.last; this.due = 0; }
  at(i) { return this.ms * this.rel[i] / this.rel[this.i]; } // what a picture should need at level i
  get bottom() { return Math.max(this.floor, this.top); }
  get least() { return this.free ? this.at(Math.max(this.floor, this.top)) : this.ms; } // what a picture needs at the floor
  try(k) { let j = this.i + 1; while (j < this.bottom && this.rel[j] > this.rel[this.i] * k) j++; return j; } // the first level that should bring enough to be seen
  fit(ms) { let i = this.top; while (i < this.bottom && this.at(i) > ms) i++; return i; }
  get end() { let j = this.bottom; while (j > this.i && this.rel[j] > this.rel[this.i] * .97) j--; return j; } // the lowest level that still helps. On an M2 step 7 needs as long as step 6
  // where to go when level i is too slow. A step up that failed goes back to where it came from, that one held, unless the place itself became heavier
  down(ms, now) { let to = Math.max(this.i + 1, this.fit(ms)); while (to > this.i + 1 && this.rel[to] > this.rel[to - 1] * .97) to--; return now - this.up < 20000 && this.ms < this.due * 1.15 ? Math.max(this.i + 1, Math.min(to, this.from)) : Math.max(this.i + 1, to); }
  learn() { const { i, ms } = this.was; this.was = null; if (!ms || !this.ms || i === this.i) return; const k = this.i, old = this.rel[k], want = Math.min(1.05, Math.max(.6, this.ms / ms * this.rel[i] / old)) * old, f = (old + want) / 2 / old; if (k > i) for (let j = k; j <= this.last; j++) this.rel[j] *= f; else for (let j = k; j > 0; j--) this.rel[j] *= f; for (let j = 1; j <= this.last; j++) this.rel[j] = Math.min(Math.max(this.low * this.first[j], Math.min(1.3 * this.first[j], this.rel[j])), this.rel[j - 1] * .995); /* what a swing in the load teaches is often wrong, so a guess never moves far */ }
}
export class AutoScale {
  constructor({ cost = COST, less = LESS, start = START, cpu = 0, floor, floorCpu } = {}) { this.C = new Hand(cost, start, floor); this.P = new Hand(less, cpu, floorCpu); this.secs = []; this.sec = null; /* the last whole seconds: the share of late pictures in each */ this.futile = 0; this.H = 0; this.ticks = []; this.k = 1; this.pace = true; this.vs = -1e9; this.noFree = 0; this.heldF = 0; this.paceTo = this.paceAt = 0; this.freeWait = 6000; this.freed = this.failed = -1e9; this.rest = REST; this.shown = 0; this.gen = 0; this.ms = 0; this.gaps = 0; this.odd = this.saw = -1e9; this.waiting = 0; this.last = 0; this.rawCard = 0; this.limit = 'none'; this.log = []; this.clear(0, 500); this.changed = 0; }
  get i() { return this.C.i; } set i(v) { this.C.i = v; } get cpu() { return this.P.i; } get card() { return this.C.ms; } get own() { return this.P.ms; }
  get base() { return this.H >= 12.4 ? this.H : 16.7; } // 60 a second, on a screen of 75 its own speed
  get strict() { return this.C.floor < this.C.last; } // the picture comes first
  get mac30() { return this.mac && this.strict && this.k === 2 && this.H > 16 && this.H < 17.4; }
  paces() { const l = [1]; for (const t of [25, 33.4]) { const k = Math.min(Math.round(t / this.H), Math.floor(36 / this.H)); if (k * this.H > this.base * 1.15 && !l.includes(k)) l.push(k); } return l; } // 60, 40 and 30 a second, as far as the screen has them. 60 Hz: 1 and 2. 120: 1, 3 and 4. 144: 1, 4 and 5. 240: 1, 6 and 8
  time(k) { return Math.max(this.base, k * this.H); }
  // the shortest even time in which the floor fits. from: not shorter than that
  even60(from = 1) { const l = this.paces().filter(k => k >= from); return l.find(k => Math.max(this.C.least, this.P.least) < this.time(k) * full(this.time(k))) || l.at(-1) || this.k; }
  // floors: [card, processor], the picture comes first. null: 60 comes first and the even 30 last. tops: the best levels that are allowed
  first(floors, tops, now) { for (const [j, h] of [this.C, this.P].entries()) { h.floor = floors ? floors[j] : h.last; h.top = tops[j]; h.shut = 0; const i = Math.max(h.top, Math.min(h.i, h.bottom)); if (h.ms) h.ms = h.at(i); h.i = i; } if (this.H && this.C.ms && this.pace) { const k = floors ? this.even60() : 1; if (k !== this.k) this.log.push([Math.round(now), 'pace', this.k, k, 'asked for']); this.k = k; this.noFree = now + 6000; this.heldAt = this.least(); } this.away(now); this.changed = now; }
  get T() { return Math.max(this.base, this.k * this.H); } // the time there is for one picture
  late(i) { const l = this.d, m = this.T + (this.H || this.T * .6) / 2; let n = 0; for (let k = i; k < l.length; k++) if (l[k] > m) n++; return n; } // pictures that missed their tick. The average hides them: 16.7 and 33.3 in turn look like 25
  clear(now, quiet) { this.gen++; this.t = []; this.d = []; this.o = []; this.q = []; this.c = []; this.f = []; this.g = []; this.quiet = now + quiet; this.from = now; this.next = 0; }
  // what was measured behind the loading picture: the card's and the processor's time at full detail, and the time between two ticks of the screen.
  // Good news is believed, bad news only by two levels and never as an even 30: on 25 December his M2 looked 2.5 times slower than it is (57.5 ms at step 4, in play under 24, because the car was still drawn in its finest shape, src/frame/pace.js). It began at step 6 and an even 30 and hardly got away from there. Whatever goes wrong with it the next time: in play a level that is too high is left within a second.
  // An even 30 from the start only when the lowest level looks more than four times too slow
  begin(card, own, tick, now = 0) {
    const { C, P } = this, c = C.i, p = P.i; if (tick > 3) this.H = tick; C.ms = card || 0; P.ms = own || 0; C.i = P.i = 0;
    if (this.strict) { this.known = C.ms; if (card || own) { this.k = this.pace && this.H > 2 ? this.even60() : 1; const T = this.T * full(this.T); C.i = card ? (this.mac ? Math.max(C.floor, C.fit(T)) : C.fit(T)) : Math.min(c, C.floor); P.i = own ? P.fit(T) : p; C.ms *= C.rel[C.i]; P.ms *= P.rel[P.i]; if (this.k > 1) { this.noFree = now + 6000; this.heldAt = this.least(); } } else { C.i = Math.min(c, C.floor); P.i = p; } this.clear(now, 300); this.changed = now; return; } if (this.pace && this.H >= 8 && Math.max(C.free ? C.at(C.last) : 0, P.free ? P.at(P.last) : 0) > this.base * 4) while ((this.k + 1) * this.H < 36) this.k++;
    const T = this.T * FIT, l = [[C, c, card], [P, p, own]].map(([h, was, ms]) => { const to = h.free && ms ? h.fit(T) : was, i = this.k > 1 ? to : Math.min(to, was + 2), x = h.at(i); return [h, i, i < to ? Math.min(x, this.T) : x]; }); for (const [h, i, ms] of l) { h.i = i; h.ms = ms; } this.clear(now, 500); this.changed = now;
  }
  // every tick of the screen, also those without a picture. true: leave this one out, so that all pictures stay equally long
  tick(v, still) {
    const d = v - this.v; this.v = v; if (d > 2 && d < 60) { const l = this.ticks; l.push(d); if (l.length > 40) l.shift(); if (l.length > 7) { const a = [...l].sort((x, y) => x - y), g = a.filter(x => x < a[2] * 1.25); if (g.length > 4) { const h = g.reduce((x, y) => x + y) / g.length; if (!this.H || h < this.H * .8 || still && g.length > 30) { if (Math.abs(h - this.H) > this.H * .1) this.clear(v, 300); const was = this.k * this.H; this.H = h; if (this.strict && was > 20) this.k = this.paces().reduce((x, k) => Math.abs(k * h - was) < Math.abs(x * h - was) ? k : x); /* the screen is quicker than it looked behind the loading picture: the same time for every picture */ } else if (Math.abs(h - this.H) < this.H * .06) this.H += (h - this.H) * .05; } } }
    const w = v - this.vs; if (this.k > 1 && w < (this.k - .5) * this.H) return true;
    if (this.waiting && v - this.last > 1500) this.waiting = 0;
    if (this.pace && this.waiting > 1 && w < Math.max(this.T, this.C.ms) * 1.6 && (this.C.ms > this.P.ms * 1.3 || this.waiting > 4) && this.waiting * this.C.ms > this.T * (this.C.ms > this.T * .95 ? 1.5 : 2.6)) {
      // On the M2 notices can arrive in pairs. A 40 ms estimate used to
      // block both 33 and 50 ms, so the spiral kept jumping to 67 ms.
      // With two pending, defer at most one refresh. Never borrow twice
      // in a row at 33 ms and keep the three-frame guard for a real stall.
      if (!this.mac30 || this.waiting > 2 || w < 2.5 * this.H && (this.C.ms > this.T || this.borrowed)) return true;
      this.borrowed = true;
    } else if (this.mac) this.borrowed = false;
    this.vs = v; return false;
  }
  busy(ms, gen = this.gen) { if (gen === this.gen && ms > 0 && ms < 2000) { this.rawCard = ms; this.c.push(ms); if (this.c.length > 60) this.c.shift(); } } // the card's own clock
  // the card has finished the picture that was made between a and b. If another one was before it, only the time since that one counts, waiting is no work
  done(a, b, now, gen = this.gen) { this.waiting = Math.max(0, this.waiting - 1); const ms = this.last > a ? now - this.last : Math.max(now - b, (now - a) * .6); if (gen === this.gen) { this.f.push(ms); this.g.push(now - Math.max(a, this.last)); if (this.f.length > 9) { this.f.shift(); this.g.shift(); } } this.last = now; } // g: the whole time from beginning to finished, the same with and without others waiting
  away(now) { this.clear(now, 500); this.secs = []; this.sec = null; this.trial = null; this.C.was = this.P.was = null; } // hidden, paused, new size: nothing before this moment and shortly after it counts
  // d: milliseconds since the last picture, own: the game's work in the callback
  picture(d, own, now) {
    if (this.busyWas !== this.loading) { this.busyWas = this.loading; this.clear(now, 300); } // what was slow while the animals arrived says nothing about play
    if (d > 250) { this.gaps++; if (this.gaps < 3) { if (d > 1000) this.away(now); return; } } else this.gaps = 0;
    this.ms = this.ms ? this.ms * .96 + d * .04 : d; { const s = this.sec ||= { from: now, n: 0, late: 0 }; s.n++; if (d > this.T + (this.H || this.T * .6) / 2) s.late++; if (now - s.from >= 1000) { this.secs.push(s.late > 1 && s.late > s.n * .06 ? s.late / s.n : 0); if (this.secs.length > 9) this.secs.shift(); this.sec = null; } } if (now < this.quiet) return; this.t.push(now); this.d.push(d); this.o.push(own); this.q.push(this.waiting); if (this.d.length > 900 || this.t[0] < now - 4000 && this.d.length > 60) for (const l of [this.t, this.d, this.o, this.q]) l.splice(0, 30);
    if (now >= this.next) { this.next = now + 110; this.judge(now); }
  }
  since(now, ms, least) { let i = this.t.length, s = 0; while (i > 0 && (s < ms || this.t.length - i < least)) s += this.d[--i]; return s < ms || this.t.length - i < least ? -1 : i; } // first of the pictures that cover the last ms
  judge(now) {
    const { C, P, T } = this, a = this.since(now, 350, 7), b = this.since(now, 1200, 12); if (a < 0) return; const load = this.loading, quick = mid(this.d.slice(a)), all = b < 0 ? 0 : (load ? mid : trim)(this.d.slice(b)), w = b < 0 ? a : b, sudden = !load && quick > T * 1.4 && this.d.slice(-3).every(x => x > T * 1.2), p = sudden || b < 0 ? quick : all, fence = mid(this.f.slice(sudden ? -3 : -9));
    if (this.c.length > 1) C.ms = Math.min(p, sudden ? mid(this.c.slice(-3)) : trim(this.c.slice(-15))); /* never more than the time between two pictures: on Apple cards a pass begins while the picture before it is still being drawn */ else if (this.f.length > 2 && (!this.clock || this.d.length > 24)) C.ms = Math.min(fence, p); else return;
    // When many pictures wait for the card, the browser stops the game in the middle of its work until there is room, in any call. That is no work of the game, so then its quickest pictures count. Measured: 1 or 2 pictures wait when the processor is the slow part, 40 to 80 when it is the card and nothing holds the game back
    const own = this.o.slice(sudden ? a : w), q = mid(this.q.slice(sudden ? a : w)); this.full = q > 3; P.ms = this.full || q > 1 && this.c.length > 1 && C.ms > p * .75 ? own.sort((x, y) => x - y)[Math.floor(own.length * .15)] : sudden || load ? mid(own) : trim(own);
    if (this.trial) { if (b < 0) return; const { h, i, was, part } = this.trial; this.trial = null; if (p > T * 1.01 && p > was * (1 - .4 * (1 - h.rel[h.i] / h.rel[i])) && !(part > .05 && this.late(b) / (this.d.length - b) < part / 2)) { h.shut = now + 60000 * 2 ** Math.min(3, h.shuts++); return this.move(now, h, i, 'no help'); } h.shuts = 0; }
    if (b >= 0) for (const h of [C, P]) if (h.was) h.learn();
    if (this.mac30 && C.i === C.floor && C.at(C.i - 1) >= T * full(T)) this.tightAt = now;
    // held at an even 30 every picture seems to take 33 ms, whatever the card needs. When it fills nearly all of that, some are ready just before the screen is refreshed and some just after: shown for 17, 33 and 50 ms in turn. A step less, but only down to the floor
    if (this.strict && b >= 0 && !load && T > this.base * 1.05 && C.ms > T * TIGHT && now > C.shut && C.i < C.bottom) { { this.limit = 'card'; return this.move(now, C, C.i + 1, 'tight ' + C.ms.toFixed(1)); } }
    if (sudden || all > T * SLOW) return this.slower(now, sudden ? quick : all, fence, sudden ? a : w); this.limit = 'none'; if (b >= 0 && (this.k === 1 || this.strict && (C.i > C.bottom || P.i > P.bottom)) && this.late(b) < 2 && this.climb(now, true)) return; // clear room does not wait for the long look at late pictures
    const e = this.since(now, 2500, 12); if (e < 0) return; const n = this.late(e), part = n / (this.d.length - e); if (!load && n > 5 && part > .04 && this.late(e + (this.d.length - e >> 1)) < n * .8 && this.late(Math.max(0, this.since(now, 800, 5))) > n * .15 && (part > .07 || Math.max(C.ms, P.ms) > T * FIT)) { const m = Math.max(C.ms, P.ms), f = m > T * FIT; return this.slower(now, f ? m : trim(this.d.slice(e)), fence, e, part); } if (part < .03 && !load) this.faster(now, trim(this.d.slice(e))); /* no step up while something loads: what is measured then is not the game */
  }
  move(now, h, i, why, trial = null) {
    const down = i > h.i; if (down) { if (now - h.up < 20000) { h.wait = Math.min(180000, h.wait * 2); h.no = now + h.wait; h.bad = h.ms / h.rel[h.i]; if (h.probing) h.probe = Math.min(480000, h.probe * 2); } else h.no = now + h.wait; h.up = -1e9; h.probing = false; }
    h.was = trial || why === 'no help' ? null : { i: h.i, ms: h.ms }; this.log.push([Math.round(now), h === this.C ? 'card' : 'cpu', h.i, i, why]); if (this.log.length > 400) this.log.shift(); h.i = i; this.heldF = 0; this.secs = []; this.sec = null; this.trial = trial; this.clear(now, 150); this.changed = now;
  }
  slower(now, p, fence, w, part = 0) {
    const { C, P, H } = this, c = C.ms / p, o = P.ms / p, l = this.d.slice(w), even = !part && l.filter(x => Math.abs(x - p) > p * .06).length < l.length * .1;
    // every picture takes equally long, and card and game both finish early: the browser holds back, as Chrome does on battery. Less detail would change nothing
    if (even && c < .8 && o < .8 && P.ms / 2 + fence < p * .95 && this.k === 1 && p > H * 1.2 && p < 70) { this.H = p; this.ticks = []; this.limit = 'screen'; return this.away(now); }
    const T = this.T * full(this.T), can = h => h.free && h.i < h.end && now > h.shut, known = this.c.length > 1, all = known && c > (this.loading ? .6 : .88) /* the card alone fills the whole time: less work for the processor can't help, and a long callback only waits for the card */, order = (known ? all || c >= o : o < .7) ? [C, P] : [P, C], sure = h => !(h === P && (this.full || all)) && (h.ms > p * .75 || h.ms > this.T * .95) && (h === P || known || o < .7), // without the card's clock a busy processor makes the card look just as busy
      clear = order.find(h => sure(h) && can(h));
    this.limit = !order.some(sure) ? 'unknown' : order[0] === C ? 'card' : 'processor';
    if (this.strict && order.some(sure)) { // the floor would not hold either: more time for every picture, and a better one
      const h = order.find(sure), l = this.paces(), next = l.find(k => k > this.k && k * H > this.T * 1.05); if (!this.loading && this.pace && next && (h.least > this.T * .9 || h.i >= h.bottom && (!part || part > .1))) return this.hold(now, this.even60(next), part ? (part * 100).toFixed() + ' % late' : 'slow ' + p.toFixed(1));
      if (!next && h.i >= h.bottom) return this.below(now, h); }
    if (clear) return this.move(now, clear, clear.down(T, now), part ? (part * 100).toFixed() + ' % late' : 'slow ' + p.toFixed(1));
    if (order.some(sure)) { const k = this.k; this.even(now); if (known || order[0] === P || k !== this.k) return; } // without the card's clock blaming the card may be wrong: when its lowest step was not enough, the other hand gets a try too
    { if (this.loading) return; if (now - this.saw > 400) this.odd = now; this.saw = now; if (now - this.odd < 900) return; const h = order.find(can); if (h) return this.move(now, h, h.try(p > this.T * 1.4 ? .7 : .85), 'try ' + p.toFixed(1), { h, i: h.i, was: p, part: this.late(w) / l.length }); } // neither side says it is the slow one: the browser's graphics process or another program. Try one, look, take it back when it did not help
    if (!order.some(sure)) this.even(now);
  }
  least() { return Math.max(this.C.least, this.P.least); } // what a picture needs with everything at its lowest (at its floor)
  // nothing left to lower. Pictures that jump between two lengths look worse than all of them at the longer one, if many of them are long
  even(now) { const { H } = this, b = this.since(now, 1500, 12); if (!this.pace || this.loading || H < 8 && !this.strict || b < 0) return; const p = trim(this.d.slice(b)), k = Math.ceil(p / H - .02), l = this.d.slice(this.since(now, 400, 5)); if (l.reduce((x, y) => x + y, 0) / l.length < p * .85) return; /* it is getting better right now */ if (k !== this.paceTo) { this.paceTo = k; this.paceAt = now; } if (k <= this.k || k * H > 36 || p / H - k + 1 < .15 || now - this.paceAt < 250) return; /* and the answer has to stay the same for a moment */ this.hold(now, k, 'uneven ' + p.toFixed(1)); }
  hold(now, k, why) {
    const up = k > this.k, was = this.T, seen = up ? 1 : (1 + this.rest) / 2; // seen: what the card shows at 30 is more than it needs at 60
    if (up) { if (now - this.freed < (this.strict ? 40000 : 20000)) { this.futile++; this.freeWait = Math.min(120000, this.freeWait * 2); this.freed = -1e9; this.failed = now; if (this.shown && this.limit !== 'unknown') this.rest = Math.min(1, Math.max(.5, this.least() / this.shown)); } this.heldAt = this.least(); this.noFree = now + (this.limit === 'unknown' ? Math.min(6e5, 15 * this.freeWait) : this.freeWait); this.heldF = mid(this.g) * .9; }
    else { this.freed = now; this.shown = this.least(); this.heldF = 0; }
    this.log.push([Math.round(now), 'pace', this.k, k, why]); this.k = k; if (this.T !== was) for (const h of [this.C, this.P]) if (h.free) { h.i = Math.max(h.top, this.strict ? 0 : h.i - 3, h.fit(this.T * full(this.T) / seen)); h.no = now + 3000; h.was = null; } this.secs = []; this.sec = null; this.clear(now, 150); this.changed = now;
  }
  faster(now, p) {
    const { C, P, T, H, k } = this, calm = now - this.changed; if (k === 1 && calm > 60000) { this.freeWait = 6000; this.futile = 0; }
    if (this.strict && this.pace && k > 1 && k * H > this.base * 1.05) { const j = this.sooner(now, calm); if (j < k) return this.hold(now, j, 'room'); return this.climb(now); }
    if (this.pace && H >= 8) { if (k === 1 && 2 * H < 17.5 && p / H > 1.6 && calm > 3000) return this.hold(now, 2, 'uneven ' + p.toFixed(1)); // a screen of 120: an even 60 instead of 8 and 17 ms in turn
      const f = this.g.length > 8 ? mid(this.g) : 0, over = f && f < this.heldF * .7; if (k > 1 && !over && calm > 1500) this.heldF = Math.max(this.heldF, f); // over: pictures are finished much sooner than when this began, so what held them up is gone
      const fits = j => { const t = Math.max(this.base, j * H); return t < Math.max(this.base, (j + 1) * H) ? this.least() * (now - this.failed > 120000 ? Math.min(this.rest, .8) : this.rest) < t * .9 : Math.max(C.ms, P.ms) < H * 1.35; }; let j = k; if (over) while (j > 1 && fits(j - 1)) j--; else if (k > 1 && (now > this.noFree || this.c.length > 1 && this.least() < this.heldAt * .7) && fits(k - 1)) j--; if (j < k) return this.hold(now, j, over ? 'over' : 'room'); }
    this.climb(now);
  }
  // at the floor or below it, at the longest time, and still too slow: one step, when each of the last seconds had late pictures and the step should help. While files arrive it has to be so for longer
  below(now, h) {
    const n = this.loading ? HARD * 2 : this.secs.slice(1 - HARD).every(x => x > .2) ? HARD - 1 : HARD; /* 25 a second or less: a second sooner */ if (!h.free || h.i >= h.last || h.rel[h.i + 1] > h.rel[h.i] * .97 || this.secs.length < n || !this.secs.slice(-n).every(x => x)) return;
    h.rest = now - h.deepAt < 15000 ? Math.min(10000, h.rest * 2) : 2000; const wait = h.wait; this.move(now, h, h.i + 1, 'no even 30, ' + h.ms.toFixed(1)); h.wait = wait; h.bad = h.ms / h.rel[h.i - 1]; h.no = now + h.rest;
  }
  // back to a shorter time for every picture, when the floor fits into it. What the card shows at 30 is more than it needs at 60 (rest), so without any doubt only what fits as it is.
  // One try on the kind guess (62 percent) after half a minute when the measuring behind the loading picture said more than play does (doubt), and later only when the place has become a lot lighter
  sooner(now, calm) {
    const { C, P, H, k } = this, l = this.paces().filter(j => j < k), j = l.at(-1), t = this.time(j) * (j * H > 17.5 ? .9 : 1) /* from 30 to 40 only with some room: the picture comes first */, n = this.least(), f = this.g.length > 8 ? mid(this.g) : 0, over = f && f < this.heldF * .7; if (!over && calm > 1500) this.heldF = Math.max(this.heldF, f);
    if (this.known && calm > 1200) { const r = this.known * C.rel[C.floor] / 1.1 / C.least; this.rest = Math.min(1, Math.max(REST, r)); this.doubt = r > 1; this.known = 0; } /* behind the loading picture the chip had no time to clock down, and he still stands at the same place */
    const go = P.least < t * full(t) && (n < t * full(t) ? calm > 1500 && (now > this.noFree || over) : n * (now - this.failed > 120000 ? Math.min(this.rest, .8) : this.rest) < t * .86 ? now > this.noFree : this.doubt && !this.futile && n * REST < t * .86 && now > this.noFree + 30000 || (over || n < this.heldAt * .7) && now > this.noFree && n * (j * H > 17.5 ? .9 : this.mac30 ? this.rest : REST) < t * .86 && this.futile < 3);
    return go ? j === 1 && 2 * H > 15 && 2 * H < 17.5 ? 2 : j : k;
  }
  // clear: only when there is a lot of room, but then at once
  climb(now, clear = false) {
    const { C, P, T } = this, calm = now - this.changed; if (clear && calm < 1200) return false;
    // At step 3 the Mac can stay without paint rays despite 6 ms to spare.
    // After 20 s accept a predicted 1 ms margin for restoring step 2.
    const restore = this.mac30 && C.i === C.floor + 1 && calm > 20000 ? .97 : .95;
    const F = full(T), slack = this.strict && this.k * this.H > this.base * 1.05; /* at 30 the chip clocks down and looks slower than it is: a try is worth it after 8 s, not after 45 */ let best = null, to = 0, low = 1e9, probing = false; for (const h of [C, P]) { if (now - h.up > 20000 && h.up > 0) { h.wait = 6000; h.up = -1e9; if (h.probing) h.probe = 45000; h.probing = false; } if (!h.free || h.i <= h.top || !h.ms || now < h.shut) continue; const next = h.at(h.i - 1), deep = this.strict && h.i > h.bottom, lighter = h.ms / h.rel[h.i] < h.bad * (deep ? .88 : .8); if (deep ? h.ms < T - SPARE * T / 33.3 && next < T * (h === C ? restore : .95) && calm > 1900 && (now > h.no || lighter) : clear ? next < T * CLEAR && (now > h.no || lighter) : next < T * F ? calm > (slack ? 2400 : 4000) && (now > h.no || lighter) : next < T * (slack ? 1 : 1.15) && calm > h.probe * (slack ? .18 : next < T * .92 ? .33 : 1) && now > h.no) if (next / T < low) { low = next / T; best = h; probing = !deep && next >= T * F; to = deep ? h.i - (h.i - 2 >= h.bottom && h.at(h.i - 2) < T * F ? 2 : 1) : Math.max(h.top, h.i - 2, Math.min(h.i - 1, h.fit(T * .7))); } }
    // a card with little to do runs slower to save power, so its time looks longer than it has to be. Now and then one step up is worth a try
    // All five tries above step 2 in his 325 s ride came back within 4 s.
    // Keep the full effects. Resize only after six seconds with room to spare.
    // The bends of the lap cost a quarter more than its quiet stretches. A better step that has not about this quarter to spare is taken back in the next bend: 14 late pictures a lap instead of 5 (M, his M2 in Dia, 28 December). A faster Mac still climbs
    if (this.mac30 && best === C && C.i <= C.floor && (probing || calm < 6000 || now - this.tightAt < 6000 || C.at(to) > T * .76)) return false;
    if (!best) return false; best.from = best.i; best.due = best.at(to); this.move(now, best, to, probing ? 'probe' : 'room'); best.up = now; if (best.i >= best.floor) best.deepAt = now; best.probing = probing; return true;
  }
}
// The card's own clock: when each pass began and ended. The time it was busy is all of them laid over each other, so waiting for the processor does not count.
// Every pass goes through the encoder, three.js's as well as our own and the smoothing's, so it is asked there. null when the browser or the card has no such clock, then the control uses the time until a picture was finished.
// start() before a picture, stop(gen) after it. tell(ms, gen) comes two or three pictures later.
export function cardClock(d, N = 256) {
  if (!d?.features?.has('timestamp-query')) return null;
  try {
    const set = d.createQuerySet({ type: 'timestamp', count: N }), res = d.createBuffer({ label: 'card clock', size: N * 8, usage: 0x200 | 4 }), out = [0, 1, 2].map(() => d.createBuffer({ label: 'card clock', size: N * 8, usage: 8 | 1 })), E = globalThis.GPUCommandEncoder.prototype; let on = false, k = 0, dead = 0; const me = { tell: null, passes: 0 };
    for (const f of ['beginRenderPass', 'beginComputePass']) { const own = E[f]; E[f] = function (p) { if (!on || k + 2 > N || p?.timestampWrites) return own.call(this, p); const q = { ...p, timestampWrites: { querySet: set, beginningOfPassWriteIndex: k, endOfPassWriteIndex: k + 1 } }; k += 2; return own.call(this, q); }; }
    me.start = () => { on = out.length > 0 && dead < 3; k = 0; return on; }; me.stop = gen => {
      if (!on) return; on = false; me.passes = k / 2; if (!k) return; const b = out.pop(), n = k * 8, e = d.createCommandEncoder(); e.resolveQuerySet(set, 0, k, res, 0); e.copyBufferToBuffer(res, 0, b, 0, n); d.queue.submit([e.finish()]);
      b.mapAsync(1, 0, n).then(() => { const a = new BigUint64Array(b.getMappedRange(0, n)), l = []; for (let i = 0; i < a.length; i += 2) { const t = Number(a[i] - a[0]) / 1e6, u = Number(a[i + 1] - a[0]) / 1e6; if (u > t && u - t < 5000) l.push([t, u]); } b.unmap(); out.push(b); l.sort((x, y) => x[0] - y[0]); let busy = 0, end = -1e12; for (const [t, u] of l) if (u > end) { busy += u - Math.max(t, end); end = u; } if (busy > .05 && busy < 5000) { dead = 0; me.tell?.(busy, gen); } else dead++; }, () => { dead = 9; });
    }; return me;
  } catch (e) { console.warn('no card clock', e); return null; }
}
