// The line of the loading. It follows what is really done: bytes that arrived and steps that are finished, turned into time. No drawing in here, so Node can test it (tools/check/line.mjs).
// A step is one place of src/game/join/list.js, then 'shaders' and 'last'. plan: { step: [seconds of work without waiting for files, MB it fetches] }, from the last start on this computer or from FIRST.
// The line stands at time gone / (time gone + time still needed). What is still needed: the MB still to come at the speed the line really has, and the work that is left. It never goes back and never quite stands still.
// side: the files of all steps come side by side from the beginning (src/game/ahead.js), so what counts is the longer of the two, files or work, and then the shaders.
export const WORDS = { light: 'the sky', world: 'the road', road: 'the road', buildings: 'the towers', water: 'the water', plants: 'the flowers', props: 'things along the road', driving: 'the car', car: 'the car', paint: 'the paint', cabin: 'the seats', her: 'the driver', men: 'the driver', fight: 'the driver', effects: 'dust and birds', sound: 'the sound', trace: 'the reflections', menu: 'the reflections' };
const AFTER = new Set(['shaders', 'last']);
export class Line {
  constructor(plan, { speed = 3, side = false } = {}) { this.plan = plan; this.side = side; this.busy = 0; this.names = Object.keys(plan); this.speed = speed; this.now = ''; this.done = new Set(); this.t0 = this.from = 0; this.got0 = this.got = 0; this.wait = 0; this.last = 0; this.p = 0; this.goal = 0; this.start = 0; this.dur = 1; this.made = {}; }
  begin(t) { this.t0 = this.from = this.last = this.start = t; return this; }
  // t: seconds, got: MB so far, open: does the step wait for a file, any: is a file under way at all. Call it about once a second and at every step
  see(t, got, open, any = open) { const d = t - this.last; if (open && d > 0 && !AFTER.has(this.now)) this.wait += d;      /* behind the shaders only sharper pictures arrive, nobody waits for them */ if (any && d > 0) this.busy += d; this.last = t; this.got = got; }
  step(name, t, got, open = false, any = open) {
    this.see(t, got, open, any); if (this.now) { const all = t - this.from, w = Math.min(all, this.wait); this.made[this.now] = [+(all - w).toFixed(2), +(got - this.got0).toFixed(2)]; this.done.add(this.now); } this.now = name; this.from = t; this.got0 = got; this.wait = 0; return this;
  }
  get rate() { return (this.got + this.speed) / (this.busy + 1); }                                                    // MB a second: the guess counts as much as one second of measuring
  get slow() { let a = .5, b = .5; for (const n of this.done) if (this.plan[n]) { a += this.made[n][0]; b += this.plan[n][0]; } return Math.max(.3, Math.min(8, a / b)); }      // this computer against the plan: 2 takes twice as long
  // Where the line should run to now and in how many seconds. all: MB in the whole start
  look(t, open = false) {
    const r = this.rate, k = this.slow, gone = Math.max(.001, t - this.t0), P = this.plan[this.now] || [.3, 0], mb = this.got - this.got0, here = t - this.from; let left = Math.max(P[0] * k - Math.max(0, here - this.wait), .12 * here, .2) + Math.max(P[1] - mb, open ? .5 : 0) / r, later = 0, all = this.got + Math.max(P[1] - mb, 0); const at = this.names.indexOf(this.now);
    this.names.forEach((n, i) => { if (this.done.has(n) || n === this.now || i < at) return; const q = this.plan[n]; later += q[0] * k + q[1] / r; all += q[1]; }); if (this.now === '') return { goal: 1, seconds: .4, all: this.got, speed: r };
    if (this.side) {      // side by side: files and work at the same time
      left = Math.max(P[0] * k - Math.max(0, here - this.wait), .12 * here, open ? 1 : .2); let before = 0, after = 0; all = 0; this.names.forEach((n, i) => { const q = this.plan[n]; if (!AFTER.has(n)) all += q[1]; if (this.done.has(n) || n === this.now || i < at) return; if (AFTER.has(n)) after += q[0] * k; else before += q[0] * k; });
      const more = Math.max(0, all - this.got) / r; later = AFTER.has(this.now) ? after : Math.max(before, more - left) + after; all = Math.max(all, this.got); }
    const stood = this.start === undefined ? 0 : this.p + (this.goal - this.p) * Math.min(1, (t - this.start) / this.dur), goal = Math.min(.985, Math.max((gone + left) / (gone + left + later + .01), stood + .002)); this.p = stood; this.goal = goal; this.start = t; this.dur = left; return { goal, seconds: left, all, speed: r, stood };
  }
}
