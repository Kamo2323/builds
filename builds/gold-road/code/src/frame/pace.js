// Playing: how much the graphics card and the processor do for each picture follows this computer (src/shared/level.js has the steps, autoscale.js decides, this file wires them to the game).
//   const p = pace(view, { fixed, idle }); await p.first();       first(): a short measurement behind the loading picture, so nobody sees the first step being looked for
// The picture comes first: steps 0 to FLOOR, at 60 where that holds, else at an even 30 (or 40 on a screen of 120). Below FLOOR only when an even 30 does not hold either (autoscale.js).
//   p.quick(true)   "Quicker" in the pause menu: 60 comes first, never better than step 3 and the processor spared by one level, until it is taken back
//   p.count         { begun, done, gap } since the start: pictures begun and finished, the longest time between two (src/game/ride.js reads it and sets gap back to 0)
// &step=2 fixes the step, &ratio=1.2 the size alone, &nopace leaves everything as it is. L.dense (Retina) only makes the canvas finer, the inner picture stays page size / L.c.ratio.
// A change of step costs one picture about 5 ms more (view.size(true)), nothing is built and nothing starts again.
import { AutoScale, cardClock, COST, LESS, FLOOR, FLOOR_CPU } from './autoscale.js'; import { L, LAPTOP_STEP, FORCED, setStep, setCpu, setSlow } from '../shared/level.js'; import { files } from '../shared/files.js'; import { rest } from './shaders.js'; import { bothWays } from './first.js';
const QUICK = 3; let here = null, wish = false; export const quick = on => { wish = !!on; here?.quick(wish); };
// the inner picture is page size / L.c.ratio, whatever the canvas has
const dense = view => Math.max(1, view.renderer.getPixelRatio()); export const follow = (view, fixed = 0) => view.fit ? null : L.on(view.fit = c => { const q = (fixed || (c || L.c).ratio) * dense(view); if (Math.abs(q - view.ratio) > 1e-4) { view.ratio = q; if (view.ready) view.size(true); } });
export function pace(view, { fixed = 0, idle = () => false } = {}) {
  const ctx = view.ctx, device = view.device, nap = ms => new Promise(ok => setTimeout(ok, ms)); follow(view, fixed); rest.is = idle;
  const mac = ctx.query.get('as') === 'mac' || /apple/i.test(L.who.vendor) && /^Mac/.test(navigator.platform);
  const count = { begun: 0, done: 0, gap: 0, last: 0 }, tally = ctx.step; ctx.step = (dt, counted = false) => { const t = performance.now(); if (count.last && t - count.last > count.gap && !idle()) count.gap = t - count.last; count.last = idle() ? 0 : t; count.begun++; const p = tally(dt); if (!counted) device.queue.onSubmittedWorkDone().then(() => { count.done++; }); return p; };
  if (fixed || L.fixed) return here = { count, up: false, hold3: false, mid: 0, doubled: 0, changes: 0, get ratio() { return view.ratio / dense(view); }, async first() {}, quick() {} };
  const pick = new AutoScale({ start: L.step, cpu: L.cpu, floor: FLOOR, floorCpu: FLOOR_CPU }), clock = cardClock(device); pick.clock = !!clock; if (clock) clock.tell = (ms, gen) => { if (probe) probe.card.push(ms); else pick.busy(ms, gen); };
  pick.mac = mac; L.one = mac && !L.film ? 1 : 0;
  let held = 0, blockedAt = 0;
  let turn = 0, before = 0, n = 0, tag = 0, next = 0, off = false, probe = null, look = 0, busy = -1e9;
  const wantHold3 = () => ctx.query.has('hold3') && !off && !probe && pick.k === 2;
  const use = () => { view.setHold3?.(wantHold3()); setSlow(pick.k * pick.H > 20 && pick.H > 0); if (pick.i === L.step && pick.cpu === L.cpu) return; P.up = pick.i < L.step; setStep(pick.i); setCpu(pick.cpu); };
  // every refresh of the screen asks here first (src/shared/ctx.js). true: no picture this time, so that all pictures stay equally long
  ctx.skip = t => {
    const o = !probe && (document.hidden || idle());
    if (o !== off) { off = o; view.setHold3?.(wantHold3()); pick.away(t); before = held = blockedAt = 0; }
    if (o) return false;
    if (pick.tick(t) && !probe) {
      if (mac && t - pick.vs >= (pick.k - .5) * pick.H) {
        if (!held) blockedAt = pick.waiting;
        held++;
      }
      return true;
    }
    if (probe && pick.waiting > 1) return true; // measure with two pictures under way
    turn = t; return false;
  };
  const step = ctx.step; ctx.step = dt => {
    if (!turn) return step(dt); const t = turn, a = performance.now(), timed = !!clock && n >= next && clock.start(); turn = 0; if (timed) next = n + (probe ? 1 : 3 + (mac ? tag++ : n) % 3); /* not always the same distance: the water mirror and the sun's rings come in a rhythm of their own */ n++;
    view.presentHeld?.();
    const p = step(dt, mac), b = performance.now(), gen = pick.gen, every = pick.k, qm = pick.C.top > 0, st = pick.i; if (timed) clock.stop(gen); pick.waiting++; device.queue.onSubmittedWorkDone().then(() => { const c = performance.now(); if (mac) count.done++; if (probe) { if (probe.last) probe.done.push(c - probe.last); probe.last = c; pick.waiting = Math.max(0, pick.waiting - 1); pick.last = c; } else { pick.done(a, b, c, gen); P.doneTrace?.(t, a, b, c, every, qm, st); } });
    if (mac && !probe) { P.trace?.(t, a, b, before, held, blockedAt); held = blockedAt = 0; }
    if (probe) probe.own.push(b - a); else if (before) { if (t > look) { look = t + 500; if (files.progress(9).open > 0) busy = t; pick.loading = t - busy < 2500; /* files come in bursts: every change of this would begin the measuring again */ } pick.picture(t - before, b - a, t); use(); } before = t; return p;
  };
  const P = here = { pick, count, up: false, get hold3() { return !!view.hold3Active; }, get mid() { return pick.ms; }, get doubled() { return pick.d.length ? pick.late(0) / pick.d.length : 0; }, get changes() { return pick.log.length; }, get ratio() { return view.ratio / dense(view); },
    // Best of three: the card needs a moment to wake up, and other programs come in between. Two seconds at the most, a page in the background gets no pictures at all.
    // Bad news is only believed by two levels (autoscale.js, begin), so a slow start is measured no longer than half a second: his M2 waited 1.7 s here
    async first() {
      ctx.measuring = true; /* all shaders are there: the car stops showing its finest shape with every hidden part (src/car/web.js). That was 6.7 of 12.2 ms here and the reason why his M2 looked 2.5 times slower than it is */ await nap(60);
      const low = l => [...l].sort((x, y) => x - y)[l.length >> 1], best = l => Math.min(...[0, 1, 2].map(i => low(l.slice(l.length - (3 - i) * 5, l.length - (2 - i) * 5))).filter(x => x > 0)), m = probe = { card: [], own: [], done: [] }, end = performance.now() + 2200; view.setHold3?.(false); const slow = () => performance.now() > end - 1700 && m.done.length > 6 && (!mac || !clock || m.card.length > 7) && low(m.done.slice(-5)) > pick.base * 1.5; while (performance.now() < end && (m.own.length < 24 || clock && m.card.length < 15) && !slow()) await nap(30); const first = await bothWays(view, m, nap) /* with or without the pass for depth and normals */; probe = null;
      /* the card's clock, but never more than the time from one finished picture to the next */ const some = l => l.length >= 15 && !mac ? best(l) : l.length > 3 ? low(l) : 0, x = some(m.card), y = some(m.done.slice(4)), card = x && y ? Math.min(x, y) : x || y, own = m.own.length >= 15 ? best(m.own) : 0, t = performance.now(); P.found = { inner0: +P.ratio.toFixed(3), step: L.step, card, own, tick: pick.H, pictures: m.own.length, cards: m.card.map(x => +x.toFixed(1)), dones: m.done.map(x => +x.toFixed(1)), owns: m.own.map(x => +x.toFixed(1)), first };
      // standing still, with nothing to do: driving takes about a tenth more
      // the floor does not even hold 30: then the canvas of a Retina screen gets fewer points for each of the page. Only here, behind the loading picture
      const less = L.own ? 1.25 : 1; if (L.dense > less && FORCED.dense === null && card * 1.1 / COST[L.step] * COST[FLOOR] > 33) { L.dense = less; view.renderer.setPixelRatio(Math.min(less, view.renderer.getPixelRatio())); }
      if (m.own.length > 4) pick.begin(card * 1.1 / COST[L.step], own * 1.15 / LESS[L.cpu], pick.H, t);
      if (!pick.H) unmeasured();
      pick.d.length = 0; before = 0; if (wish) P.quick(true); else use(); Object.assign(P.found, { took: L.step, cpu: L.cpu, every: pick.k, inner: +P.ratio.toFixed(3), dense: dense(view) }); if (m.own.length > 4) await nap(120);
    },
    quick(on) {
      const top = L.laptop ? LAPTOP_STEP : QUICK, C = pick.C, slow = on && mac && (C.ms ? C.at(C.last) * 1.35 > pick.base * .9 : L.mem >= 2);
      const floors = slow || L.laptop ? [top, 1] : null;
      pick.first(on ? floors : [FLOOR, FLOOR_CPU], on ? [top, 1] : [0, 0], performance.now()); use();
    } };
  // main.js skips first() in a background tab. Even a foreground probe
  // can finish before Chrome gives enough regular ticks to measure Hz.
  // Keep the measured step when available. tick() refines the estimate.
  function unmeasured() {
    if (!mac || L.mem !== 2) return;
    pick.H = 1000 / 60;
    pick.k = 2;
    if (!pick.C.ms) pick.i = FLOOR;
  }
  if (mac && L.mem === 2 && document.hidden) { unmeasured(); use(); }
  if (wish) P.quick(true); return P;
}
