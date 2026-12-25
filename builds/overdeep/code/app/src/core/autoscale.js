// Keeps the game smooth on any computer while somebody plays. It has two hands and moves only the one that is the limit:
// the card hand (L.card) draws fewer pixels, the processor hand (L.cpu) lets the processor do less for each picture.
// It measures three times: from one picture to the next, the game's own work inside the animation callback, and the card's work by the card's own clock (cardClock below).
// When even the lowest levels are too slow, it draws every second or third tick of the screen: an even 30 looks better than jumping between 25 and 50.
// Card: the first five steps keep the size of the shown picture and draw fewer pixels inside it, the last three also show a smaller picture.
// OUT is its share of the pixels, STEPS how large the drawn one is inside it. Under .58 the upscaler has too little to work with, so STEPS never goes there.
export const STEPS = [1, .85, .7, .64, .58, .62, .62, .62], OUT = [1, 1, 1, 1, 1, .72, .56, .45], START = 2;
// what a step costs compared to the first, between two measured cards: an RTX 3060 Ti 1 .84 .68 .62 .53 .44 .35 .30 and an M2 1 .83 .68 .63 .56 .46 .38 .39. The same for the processor levels, measured with the processor slowed down three times at five places.
// Both lists are only the start: they are corrected with what each change really brought, but never by more than 15 percent down or 30 percent up
const COST = [1, .84, .68, .625, .545, .45, .367, .345], LESS = [1, .87, .77, .72]; export const cost = i => COST[i];
const FIT = .8, SLOW = 1.07; // a level is taken when it should need under 80 percent of the time there is. Too slow is 7 percent over it, or more than 4 percent of the pictures late
export const startFor = ms => { if (!ms) return START; const i = STEPS.findIndex((_, i) => ms * cost(i) < 16.7 * FIT); return i < 0 ? STEPS.length - 1 : i; };
const mid = l => { const a = Float64Array.from(l).sort(); return a.length ? a[a.length >> 1] : 0; };
const trim = l => { const a = Float64Array.from(l).sort(), n = Math.max(1, a.length - Math.max(1, Math.ceil(a.length * .04))); let s = 0; for (let i = 0; i < n; i++) s += a[i]; return a.length ? s / n : 0; }; // the mean without the few slowest: a new shader or memory cleaning never counts
class Hand {
  constructor(rel, i) { this.rel = [...rel]; this.first = [...rel]; this.low = .85; this.i = i; this.last = rel.length - 1; this.free = true; this.ms = 0; this.reset(); }
  reset() { this.no = 0; this.wait = 6000; this.probe = 45000; this.up = -1e9; this.bad = 0; this.shut = 0; this.shuts = 0; this.was = null; this.from = this.last; this.due = 0; }
  at(i) { return this.ms * this.rel[i] / this.rel[this.i]; } // what a picture should need at level i
  try(k) { let j = this.i + 1; while (j < this.last && this.rel[j] > this.rel[this.i] * k) j++; return j; } // the first level that should bring enough to be seen
  fit(ms) { let i = 0; while (i < this.last && this.at(i) > ms) i++; return i; }
  get end() { let j = this.last; while (j > this.i && this.rel[j] > this.rel[this.i] * .97) j--; return j; } // the lowest level that still helps. On an M2 step 7 needs as long as step 6
  // where to go when level i is too slow. A step up that failed goes back to where it came from, that one held, unless the place itself became heavier
  down(ms, now) { let to = Math.max(this.i + 1, this.fit(ms)); while (to > this.i + 1 && this.rel[to] > this.rel[to - 1] * .97) to--; return now - this.up < 20000 && this.ms < this.due * 1.15 ? Math.max(this.i + 1, Math.min(to, this.from)) : to; }
  learn() { const { i, ms } = this.was; this.was = null; if (!ms || !this.ms || i === this.i) return; const k = this.i, old = this.rel[k], want = Math.min(1.05, Math.max(.6, this.ms / ms * this.rel[i] / old)) * old, f = (old + want) / 2 / old; if (k > i) for (let j = k; j <= this.last; j++) this.rel[j] *= f; else for (let j = k; j > 0; j--) this.rel[j] *= f; for (let j = 1; j <= this.last; j++) this.rel[j] = Math.min(Math.max(this.low * this.first[j], Math.min(1.3 * this.first[j], this.rel[j])), this.rel[j - 1] * .995); /* what a swing in the load teaches is often wrong, so a guess never moves far */ }
}
export class AutoScale {
  constructor(steps = STEPS, start = START) { this.steps = steps; this.C = new Hand(steps.map((_, i) => cost(i)), start); this.P = new Hand(LESS, 0); this.H = 0; this.ticks = []; this.k = 1; this.pace = true; this.vs = -1e9; this.noFree = 0; this.heldF = 0; this.paceTo = this.paceAt = 0; this.freeWait = 6000; this.freed = -1e9; this.gen = 0; this.ms = 0; this.gaps = 0; this.odd = this.saw = -1e9; this.waiting = 0; this.last = 0; this.limit = 'none'; this.log = []; this.clear(0, 500); this.changed = 0; }
  get i() { return this.C.i; } set i(v) { this.C.i = v; } get cpu() { return this.P.i; } get scale() { return this.steps[this.i]; } get out() { return OUT[this.i]; } get card() { return this.C.ms; } get own() { return this.P.ms; }
  get base() { return this.H >= 12.4 ? this.H : 16.7; } // 60 a second, on a screen of 75 its own speed
  get T() { return Math.max(this.base, this.k * this.H); } // the time there is for one picture
  late(i) { const l = this.d, m = this.T + (this.H || this.T * .6) / 2; let n = 0; for (let k = i; k < l.length; k++) if (l[k] > m) n++; return n; } // pictures that missed their tick. The average hides them: 16.7 and 33.3 in turn look like 25
  clear(now, quiet) { this.gen++; this.t = []; this.d = []; this.o = []; this.q = []; this.c = []; this.f = []; this.g = []; this.quiet = now + quiet; this.from = now; this.next = 0; }
  // what the loading screen measured in the heaviest places: the card's and the processor's time at full detail, and the time between two ticks of the screen
  begin(card, own, tick, now = 0) { const { C, P } = this; if (tick > 3) this.H = tick; C.ms = card || 0; P.ms = own || 0; const c = C.i, p = P.i; C.i = P.i = 0; if (this.pace && this.H >= 8) while (this.k * this.H < 33 && Math.max(C.free ? C.at(C.last) : 0, P.free ? P.at(P.last) : 0) > this.T * 1.4) this.k++; const T = this.T * FIT, a = card ? C.fit(T) : c, b = own ? P.fit(T) : p; C.i = C.free ? a : c; P.i = P.free ? b : p; this.C.ms = C.at(C.i); this.clear(now, 500); this.changed = now; }
  // every tick of the screen, also those without a picture. true: leave this one out, so that all pictures stay equally long
  tick(v, still) {
    const d = v - this.v; this.v = v; if (d > 2 && d < 60) { const l = this.ticks; l.push(d); if (l.length > 40) l.shift(); if (l.length > 7) { const a = [...l].sort((x, y) => x - y), g = a.filter(x => x < a[2] * 1.25); if (g.length > 4) { const h = g.reduce((x, y) => x + y) / g.length; if (!this.H || h < this.H * .8 || still && g.length > 30) { if (Math.abs(h - this.H) > this.H * .1) this.clear(v, 300); this.H = h; } else if (Math.abs(h - this.H) < this.H * .06) this.H += (h - this.H) * .05; } } }
    const w = v - this.vs; if (this.k > 1 && w < (this.k - .5) * this.H) return true;
    if (this.waiting && v - this.last > 1500) this.waiting = 0; if (this.pace && this.waiting > 1 && w < Math.max(this.T, this.C.ms) * 1.6 && (this.C.ms > this.P.ms * 1.3 || this.waiting > 4) && this.waiting * this.C.ms > this.T * (this.C.ms > this.T * .95 ? 1.5 : 2.6)) return true; // the card still has two pictures to draw. One more would only wait and make the mouse feel late
    this.vs = v; return false;
  }
  busy(ms, gen = this.gen) { if (gen === this.gen && ms > 0 && ms < 2000) { this.c.push(ms); if (this.c.length > 60) this.c.shift(); } } // the card's own clock
  // the card has finished the picture that was made between a and b. If another one was before it, only the time since that one counts, waiting is no work
  done(a, b, now, gen = this.gen) { this.waiting = Math.max(0, this.waiting - 1); const ms = this.last > a ? now - this.last : Math.max(now - b, (now - a) * .6); if (gen === this.gen) { this.f.push(ms); this.g.push(now - Math.max(a, this.last)); if (this.f.length > 9) { this.f.shift(); this.g.shift(); } } this.last = now; } // g: the whole time from beginning to finished, the same with and without others waiting
  away(now) { this.clear(now, 500); this.trial = null; this.C.was = this.P.was = null; } // hidden, paused, new size: nothing before this moment and shortly after it counts
  // d: milliseconds since the last picture, own: the game's work in the callback
  picture(d, own, now) {
    if (this.busyWas !== this.loading) { this.busyWas = this.loading; this.clear(now, 300); } // what was slow while the animals arrived says nothing about play
    if (d > 250) { this.gaps++; if (this.gaps < 3) { if (d > 1000) this.away(now); return; } } else this.gaps = 0;
    this.ms = this.ms ? this.ms * .96 + d * .04 : d; if (now < this.quiet) return; this.t.push(now); this.d.push(d); this.o.push(own); this.q.push(this.waiting); if (this.d.length > 900 || this.t[0] < now - 4000 && this.d.length > 60) for (const l of [this.t, this.d, this.o, this.q]) l.splice(0, 30);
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
    if (sudden || all > T * SLOW) return this.slower(now, sudden ? quick : all, fence, sudden ? a : w); this.limit = 'none';
    const e = this.since(now, 2500, 12); if (e < 0) return; const n = this.late(e), part = n / (this.d.length - e); if (!load && n > 5 && part > .04 && this.late(e + (this.d.length - e >> 1)) < n * .8 && this.late(Math.max(0, this.since(now, 800, 5))) > n * .15 && (part > .07 || Math.max(C.ms, P.ms) > T * FIT)) { const m = Math.max(C.ms, P.ms), f = m > T * FIT; return this.slower(now, f ? m : trim(this.d.slice(e)), fence, e, part); } if (part < .03) this.faster(now, trim(this.d.slice(e)));
  }
  move(now, h, i, why, trial = null) {
    const down = i > h.i; if (down) { if (now - h.up < 20000) { h.wait = Math.min(180000, h.wait * 2); h.no = now + h.wait; h.bad = h.ms / h.rel[h.i]; if (h.probing) h.probe = Math.min(480000, h.probe * 2); } else h.no = now + h.wait; h.up = -1e9; h.probing = false; }
    h.was = trial || why === 'no help' ? null : { i: h.i, ms: h.ms }; this.log.push([Math.round(now), h === this.C ? 'card' : 'cpu', h.i, i, why]); if (this.log.length > 60) this.log.shift(); h.i = i; this.heldF = 0; this.trial = trial; this.clear(now, 150); this.changed = now;
  }
  slower(now, p, fence, w, part = 0) {
    const { C, P, H } = this, c = C.ms / p, o = P.ms / p, l = this.d.slice(w), even = !part && l.filter(x => Math.abs(x - p) > p * .06).length < l.length * .1;
    // every picture takes equally long, and card and game both finish early: the browser holds back, as Chrome does on battery. Less detail would change nothing
    if (even && c < .8 && o < .8 && P.ms / 2 + fence < p * .95 && this.k === 1 && p > H * 1.2 && p < 70) { this.H = p; this.ticks = []; this.limit = 'screen'; return this.away(now); }
    const T = this.T * FIT, can = h => h.free && h.i < h.end && now > h.shut, known = this.c.length > 1, all = known && c > (this.loading ? .6 : .88) /* the card alone fills the whole time: less work for the processor can't help, and a long callback only waits for the card */, order = (known ? all || c >= o : o < .7) ? [C, P] : [P, C], sure = h => !(h === P && (this.full || all)) && (h.ms > p * .75 || h.ms > this.T * .95) && (h === P || known || o < .7), // without the card's clock a busy processor makes the card look just as busy
      clear = order.find(h => sure(h) && can(h));
    this.limit = !order.some(sure) ? 'unknown' : order[0] === C ? 'card' : 'processor';
    if (clear) return this.move(now, clear, clear.down(T, now), part ? (part * 100).toFixed() + ' % late' : 'slow ' + p.toFixed(1));
    if (order.some(sure)) { const k = this.k; this.even(now); if (known || order[0] === P || k !== this.k) return; } // without the card's clock blaming the card may be wrong: when its lowest step was not enough, the other hand gets a try too
    { if (this.loading) return; if (now - this.saw > 400) this.odd = now; this.saw = now; if (now - this.odd < 900) return; const h = order.find(can); if (h) return this.move(now, h, h.try(p > this.T * 1.4 ? .7 : .85), 'try ' + p.toFixed(1), { h, i: h.i, was: p, part: this.late(w) / l.length }); } // neither side says it is the slow one: the browser's graphics process or another program. Try one, look, take it back when it did not help
    if (!order.some(sure)) this.even(now);
  }
  least() { const { C, P } = this; return Math.max(C.free ? C.at(C.last) : C.ms, P.free ? P.at(P.last) : P.ms); } // what a picture needs with everything at its lowest
  // nothing left to lower. Pictures that jump between two lengths look worse than all of them at the longer one, if many of them are long
  even(now) { const { H } = this, b = this.since(now, 1500, 12); if (!this.pace || this.loading || H < 8 || b < 0) return; const p = trim(this.d.slice(b)), k = Math.ceil(p / H - .02), l = this.d.slice(this.since(now, 400, 5)); if (l.reduce((x, y) => x + y, 0) / l.length < p * .85) return; /* it is getting better right now */ if (k !== this.paceTo) { this.paceTo = k; this.paceAt = now; } if (k <= this.k || k * H > 36 || p / H - k + 1 < .15 || now - this.paceAt < 250) return; /* and the answer has to stay the same for a moment */ this.hold(now, k, 'uneven ' + p.toFixed(1)); }
  hold(now, k, why) { if (k > this.k && now - this.freed < 20000) { this.freeWait = Math.min(120000, this.freeWait * 2); this.freed = -1e9; } if (k > this.k) this.heldAt = this.least(); if (k > this.k) this.noFree = now + (this.limit === 'unknown' ? Math.min(6e5, 15 * this.freeWait) : this.freeWait); else this.freed = now; this.heldF = k > this.k ? mid(this.g) * .9 : 0; this.log.push([Math.round(now), 'pace', this.k, k, why]); const was = this.T; this.k = k; if (this.T !== was) for (const h of [this.C, this.P]) if (h.free) { h.i = Math.max(h.i - 3, h.fit(this.T * FIT)); h.no = now + 3000; h.was = null; } this.clear(now, 150); this.changed = now; }
  faster(now, p) {
    const { C, P, T, H, k } = this, calm = now - this.changed; if (k === 1 && calm > 60000) this.freeWait = 6000;
    if (this.pace && H >= 8) { if (k === 1 && 2 * H < 17.5 && p / H > 1.6 && calm > 3000) return this.hold(now, 2, 'uneven ' + p.toFixed(1)); // a screen of 120: an even 60 instead of 8 and 17 ms in turn
      const f = this.g.length > 8 ? mid(this.g) : 0, over = f && f < this.heldF * .7; if (k > 1 && !over && calm > 1500) this.heldF = Math.max(this.heldF, f); // over: pictures are finished much sooner than when this began, so what held them up is gone
      const fits = j => { const t = Math.max(this.base, j * H); return t < Math.max(this.base, (j + 1) * H) ? this.least() < t * .9 : Math.max(C.ms, P.ms) < H * 1.35; }; let j = k; if (over) while (j > 1 && fits(j - 1)) j--; else if (k > 1 && (now > this.noFree || this.c.length > 1 && this.least() < this.heldAt * .7) && fits(k - 1)) j--; if (j < k) return this.hold(now, j, over ? 'over' : 'room'); }
    let best = null, to = 0, low = 1e9, probing = false; for (const h of [C, P]) { if (now - h.up > 20000 && h.up > 0) { h.wait = 6000; h.up = -1e9; if (h.probing) h.probe = 45000; h.probing = false; } if (!h.free || !h.i || !h.ms || now < h.shut) continue; const next = h.at(h.i - 1), lighter = h.ms / h.rel[h.i] < h.bad * .8; if (next < T * FIT ? calm > 4000 && (now > h.no || lighter) : next < T * 1.15 && calm > h.probe * (next < T * .92 ? .33 : 1) && now > h.no) if (next / T < low) { low = next / T; best = h; probing = next >= T * FIT; to = Math.max(h.i - 2, Math.min(h.i - 1, h.fit(T * .7))); } }
    // a card with little to do runs slower to save power, so its time looks longer than it has to be. Now and then one step up is worth a try
    if (best) { best.from = best.i; best.due = best.at(to); this.move(now, best, to, probing ? 'probe' : 'room'); best.up = now; best.probing = probing; }
  }
}
// The card's own clock: when each pass began and ended. The time it was busy is all of them laid over each other, so waiting for the processor does not count.
// null when the browser or the card has no such clock, then the control uses the time until a picture was finished.
export function cardClock(r) {
  const be = r.backend, d = be?.device, N = 128; if (!d?.features?.has('timestamp-query') || !be.initTimestampQuery) return null;
  try {
    const set = d.createQuerySet({ type: 'timestamp', count: N }), res = d.createBuffer({ size: N * 8, usage: 0x200 | 4 }), out = [0, 1, 2].map(() => d.createBuffer({ size: N * 8, usage: 8 | 1 })); let on = false, k = 0, dead = 0; const three = be.initTimestampQuery, me = { tell: null };
    be.initTimestampQuery = function (c, p) { if (!on || k + 2 > N) return three.call(this, c, p); p.timestampWrites = { querySet: set, beginningOfPassWriteIndex: k, endOfPassWriteIndex: k + 1 }; k += 2; };
    me.start = () => { on = out.length > 0 && dead < 3 && be.device === d; k = 0; }; me.stop = gen => {
      if (!on) return; on = false; if (!k) return; const b = out.pop(), n = k * 8, e = d.createCommandEncoder(); e.resolveQuerySet(set, 0, k, res, 0); e.copyBufferToBuffer(res, 0, b, 0, n); d.queue.submit([e.finish()]);
      b.mapAsync(1, 0, n).then(() => { const a = new BigUint64Array(b.getMappedRange(0, n)), l = []; for (let i = 0; i < a.length; i += 2) { const t = Number(a[i] - a[0]) / 1e6, u = Number(a[i + 1] - a[0]) / 1e6; if (u > t) l.push([t, u]); } b.unmap(); out.push(b); l.sort((x, y) => x[0] - y[0]); let busy = 0, end = -1e12; for (const [t, u] of l) if (u > end) { busy += u - Math.max(t, end); end = u; } if (busy > .05 && busy < 5000) { dead = 0; me.tell?.(busy, gen); } else dead++; }, () => { dead = 9; });
    }; return me;
  } catch (e) { console.warn('no card clock', e); return null; }
}
