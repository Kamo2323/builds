// The player. Knows nothing of the game: update(T, s) gets a plain state (probe.js makes it), play(name, T, x, y, z) puts one sound into the world at an exact time of the audio clock.
// The same code runs live and inside an OfflineAudioContext, that is how the test scene and film sound are made.
import { Bank } from './bank.js'; import { limiter } from './limiter.js'; import { TABLE, SPACES, WET } from './table.js'; import { Walls } from './walls.js';
export const db = x => 10 ** (x / 20); export const clamp = (x, a = 0, b = 1) => x < a ? a : x > b ? b : x; const NONE = {}, SOUND = 343;
export function random(seed) { let a = seed >>> 0; return () => { a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
const BUSES = ['her', 'men', 'gun', 'car', 'world', 'bed'];
export class Sound {
  static async open(ac, o = {}) { const s = new Sound(ac, o); await s.bank.open(); await s.#build(); return s; }
  constructor(ac, { seed = 1, voices = 48, hrtf = 12, mode = 'headphones', base = '/sound/', volume = 1, bank = null, trouble = null } = {}) {
    this.ac = ac; this.rnd = random(seed); this.count = voices; this.hrtf = mode === 'headphones' ? hrtf : 0; this.volume = volume; this.bank = bank || new Bank(ac, base); this.bank.ac = ac; this.trouble = trouble; /* (what, error, dead) while playing: dead means everything is silent or the engine is, index.js builds it anew */ this.soon = 0; this.loud = -30; this.missing = new Set(); this.bags = new Map(); this.kinds = new Map(); this.layers = new Map(); this.voices = [];
    this.ear = { x: 0, y: 1.6, z: 0, fx: 0, fy: 0, fz: 1, ux: 0, uy: 1, uz: 0, rx: -1, ry: 0, rz: 0 }; this.p = [0, 0, 0]; this.place = new Float32Array(SPACES.length); this.where = new Float32Array(SPACES.length); this.T = 0; this.nextMove = 0; this.block = null; this.spaceAt = null; this.on = {}; this.played = 0; this.skipped = 0; this.log = null;
  }
  gain(v = 1, to) { const g = this.ac.createGain(); g.gain.value = v; if (to) g.connect(to); return g; }
  filter(type, f, q = .707, to) { const b = this.ac.createBiquadFilter(); b.type = type; b.frequency.value = f; b.Q.value = q; if (to) b.connect(to); return b; }
  async #build() {
    const ac = this.ac; this.out = await limiter(ac); this.out.broken = e => this.trouble?.('the limiter stopped', e, true); this.out.connect(ac.destination); this.master = this.gain(this.volume, this.out); this.mix = this.gain(1, this.master);
    // Everything outside goes through the shell of the car. Open it does nothing
    this.shell = this.filter('lowpass', 20000, .5, this.mix); this.shellG = this.gain(1, this.shell); this.carShell = this.filter('highshelf', 1500, .7, this.mix); this.carShell.gain.value = 0;
    this.bus = {}; for (const b of BUSES) this.bus[b] = this.gain(1, b === 'car' ? this.carShell : b === 'her' ? this.mix : this.shellG); this.duck = this.gain(1, this.shellG); this.bus.bed.disconnect(); this.bus.bed.connect(this.duck);
    this.bus.in = this.gain(1, this.mix);
    await this.bank.load('rooms'); this.spaces = {}; this.wetOut = this.gain(1, this.shellG);
    for (const k of [...SPACES, 'long']) { const inp = this.gain(1), out = this.gain(0, this.wetOut), ir = this.bank.irs.get(k); if (ir) { const c = ac.createConvolver(); c.normalize = false; c.buffer = ir; inp.connect(c); c.connect(out); } this.spaces[k] = { in: inp, out }; }
    { const ir = this.bank.irs.get('cabin'); this.cabinIn = this.gain(1); if (ir) { const c = ac.createConvolver(); c.normalize = false; c.buffer = ir; this.cabinIn.connect(c); c.connect(this.gain(db(-9), this.mix)); } this.bus.in.connect(this.cabinIn); }
    this.walls = new Walls(this);
    for (let i = 0; i < this.count; i++) { const g = this.gain(0), lp = this.filter('lowpass', 20000, .5), d = this.gain(1), pan = ac.createPanner(); pan.panningModel = i < this.hrtf ? 'HRTF' : 'equalpower'; pan.distanceModel = 'linear'; pan.rolloffFactor = 0; const s1 = this.gain(0), s2 = this.gain(0), w = this.gain(0, this.walls.in); g.connect(lp); lp.connect(d); d.connect(pan); g.connect(s1); g.connect(s2); g.connect(w); this.voices.push({ g, lp, d, pan, s1, s2, w, src: null, end: 0, level: -99, pri: 0, kind: '', x: 0, y: 0, z: 0, near: 1, roll: 1, bus: null, sp1: null, sp2: null, free: false, near3d: i < this.hrtf, start: 0, blocked: 0 }); }
  }
  load(...packs) { return Promise.all(packs.map(p => this.bank.load(p))); }

  setEar(e) { const o = this.ear; o.x = e.x; o.y = e.y; o.z = e.z; o.fx = e.fx; o.fy = e.fy; o.fz = e.fz; o.ux = e.ux ?? 0; o.uy = e.uy ?? 1; o.uz = e.uz ?? 0; o.rx = o.fy * o.uz - o.fz * o.uy; o.ry = o.fz * o.ux - o.fx * o.uz; o.rz = o.fx * o.uy - o.fy * o.ux; }
  // World place to a direction as the ear sits: right, up, back. Returns the distance
  seen(x, y, z) { const e = this.ear, p = this.p, X = x - e.x, Y = y - e.y, Z = z - e.z, d = Math.hypot(X, Y, Z), k = 1 / Math.max(d, 1); p[0] = (X * e.rx + Y * e.ry + Z * e.rz) * k; p[1] = (X * e.ux + Y * e.uy + Z * e.uz) * k; p[2] = -(X * e.fx + Y * e.fy + Z * e.fz) * k; if (d < 1) p[2] -= 1 - d; return d; }

  // Shuffled bag: every take once, never one of the last two again right after
  #pick(name, n) { let b = this.bags.get(name); if (!b) this.bags.set(name, b = { l: [], a: -1, b: -1 }); if (n < 2) return 0; if (!b.l.length) { for (let i = 0; i < n; i++) b.l.push(i); for (let i = n - 1; i > 0; i--) { const j = this.rnd() * (i + 1) | 0; [b.l[i], b.l[j]] = [b.l[j], b.l[i]]; } } let i = b.l.length - 1; while (i > 0 && (b.l[i] === b.a || n > 2 && b.l[i] === b.b)) i--; if (b.l[i] === b.a) i = Math.max(0, i - 1); let v = b.l.splice(i, 1)[0]; if (v === b.a) v = (v + 1) % n; b.b = b.a; b.a = v; return v; }

  // o: db, rate, lp (Hz), delay (s), from (s into the take), long (s, cut), fade (s), inside (true: no place, sits in the car), clear (true: nothing between)
  play(name, T, x, y, z, o = NONE) {
    const d = TABLE[name], set = this.bank.shots.get(name); if (!d || !set) { this.missing.add(name); return null; }
    const flat = d.bus === 'in' || o.inside, dist = flat ? 1 : this.seen(x, y, z), rel = Math.max(dist, d.near * .6) / d.near, fall = flat ? 0 : 20 * d.roll * Math.log10(rel), level = d.level + (o.db || 0), now = this.T; let heard = level - fall;
    const wetOnly = d.wet || 0; if (heard + Math.max(0, wetOnly) < this.loud - 55 && d.pri < 3 || heard < -75) { this.skipped++; return null; }
    const blocked = !flat && !o.clear && dist > 5 && this.block ? this.block(x, y, z, dist) : 0; if (blocked) heard -= 9 * blocked;
    // while playing (bank-web.js) a sound is unpacked when it is first needed: 5 to 20 ms, then it still sounds. What comes later than .15 s is let go
    if (set.parts) { if (!this.bank.here(set)) { if (!o.again) { this.soon++; this.bank.fetch(set).then(() => { const t = this.ac.currentTime + .004; if (t - T < .15) this.play(name, Math.max(t, T), x, y, z, { ...o, again: true }); }, () => {}); } return { src: null, end: T + set.v[0][1] }; } set.used = now; }
    // not more of one kind than allowed, and a free voice
    let same = 0, worst = null, v = null; const want3d = !flat && dist < 14 && d.pri > 0; for (const c of this.voices) { if (c.end > now && c.kind === name) { same++; if (!worst || c.level < worst.level) worst = c; } } if (same >= d.most) v = worst;
    if (!v) { for (const c of this.voices) if (c.end <= now && (!v || c.near3d === want3d && v.near3d !== want3d)) { v = c; if (c.near3d === want3d) break; } }
    if (!v) { for (const c of this.voices) if (c.pri < d.pri || c.pri === d.pri && c.level < heard) if (!v || c.pri < v.pri || c.pri === v.pri && c.level < v.level) v = c; if (!v) { this.skipped++; return null; } }
    let start = Math.max(T + (o.delay || 0) + (flat ? 0 : Math.max(0, dist - 5) / SOUND), now + .001); if (v.end > now && v.src) { const t = now; v.g.gain.cancelScheduledValues(t); v.g.gain.setTargetAtTime(0, t, .004); try { v.src.stop(t + .02); } catch { } start = Math.max(start, t + .021); }
    const i = this.#pick(name, set.v.length), [off, dur, g] = set.v[i], rate = (o.rate || 1) * (1 + (this.rnd() * 2 - 1) * d.pitch), from = o.from || 0, len = Math.min(o.long || 99, dur - from), wobble = (this.rnd() * 2 - 1) * d.vary;
    const src = this.ac.createBufferSource(); src.buffer = set.buf || set.bufs[set.v[i][4]]; src.onended = () => { src.disconnect(); if (v.src === src) v.src = null; }; src.playbackRate.value = rate; const amp = db(level + wobble + 20 + g), t = v.g.gain; t.cancelScheduledValues(now); t.setValueAtTime(o.fade ? 0 : amp, start); if (o.fade) t.linearRampToValueAtTime(amp, start + o.fade); const end = start + len / rate; if (o.long && len < dur - from) { t.setValueAtTime(amp, Math.max(start, end - .06)); t.linearRampToValueAtTime(0, end); }
    src.connect(v.g); src.start(start, Math.max(0, off + from), len); v.src = src; v.end = end + .02; v.start = start; v.kind = name; v.pri = d.pri; v.level = heard; v.x = x; v.y = y; v.z = z; v.near = d.near; v.roll = d.roll; v.free = !flat; v.blocked = blocked;
    const bus = this.bus[o.inside ? 'in' : d.bus]; if (v.bus !== bus) { v.pan.disconnect(); v.lp.disconnect(); v.d.disconnect(); v.lp.connect(v.d); v.d.connect(v.pan); v.pan.connect(bus); v.bus = bus; }
    const f = Math.min(o.lp || 20000, flat ? 20000 : 20000 / (1 + Math.max(0, dist - 4) / 45), blocked ? 20000 - 19100 * Math.min(1, blocked * 1.3) : 20000), set1 = (p, x) => { p.cancelScheduledValues(now); p.setValueAtTime(x, start); }; set1(v.lp.frequency, f); set1(v.d.gain, flat ? 1 : db(-fall - 9 * blocked)); if (flat) { set1(v.pan.positionX, 0); set1(v.pan.positionY, 0); set1(v.pan.positionZ, -1); } else { set1(v.pan.positionX, this.p[0]); set1(v.pan.positionY, this.p[1]); set1(v.pan.positionZ, this.p[2]); }
    // echo: goes into the space where the sound happens, not where the ear is
    if (flat || d.dry) { set1(v.s1.gain, 0); set1(v.s2.gain, 0); set1(v.w.gain, 0); } else {
      const W = this.where; if (this.spaceAt && dist > 12) this.spaceAt(x, y, z, W); else W.set(this.place); let a = 0; for (let k = 1; k < W.length; k++) if (W[k] > W[a]) a = k; let b = a ? 0 : 1; for (let k = 0; k < W.length; k++) if (k !== a && W[k] > W[b]) b = k; const A = SPACES[a], B = d.long && a === 2 ? 'long' : SPACES[b], wf = -fall * .45 + wetOnly;
      this.#send(v, 's1', 'sp1', A); this.#send(v, 's2', 'sp2', B); set1(v.s1.gain, db(WET[A] + wf) * Math.sqrt(W[a])); set1(v.s2.gain, B === 'long' ? db(WET.long + wf) * Math.sqrt(W[a]) : db(WET[B] + wf) * Math.sqrt(W[b])); set1(v.w.gain, d.bus === 'gun' ? 0 : db(-fall)); }
    if (heard > this.loud) this.loud = heard; this.played++; this.log?.push([+start.toFixed(4), name, i, +heard.toFixed(1), +dist.toFixed(1)]); return v;
  }
  #send(v, s, sp, name) { const to = this.spaces[name]; if (v[sp] === to) return; v[s].disconnect(); v[s].connect(to.in); v[sp] = to; }
  stop(v, T, fade = .05) { if (!v?.src || v.end <= T) return; v.g.gain.cancelScheduledValues(T); v.g.gain.setTargetAtTime(0, T, fade / 3); try { v.src.stop(T + fade * 1.5); } catch { } v.end = T + fade * 1.5; }

  // A steady sound. kind: bus, point (has a place) or not, wet (dB into the spaces). It only runs while it can be heard. twin: two readers of different speed, so the ring is never heard as one
  layer(id, loop, { bus = 'world', point = false, wet = null, twin = true, walls = 0, keep = false } = {}) {
    const l = { id, loop, point, keep, twin, on: false, src: [], g: this.gain(0), lp: this.filter('lowpass', 20000, .5), pan: null, sends: null, level: -99, quiet: 0, amp: -1, rate: 1, f: 20000, r: -1, fnow: -1, w: null }; l.g.connect(l.lp); const to = this.bus[bus];
    if (point) { l.pan = this.ac.createPanner(); l.pan.panningModel = 'equalpower'; l.pan.distanceModel = 'linear'; l.pan.rolloffFactor = 0; l.lp.connect(l.pan); l.pan.connect(to); } else l.lp.connect(to);
    if (wet != null) { l.wet = wet; l.sends = SPACES.map(k => this.gain(0, this.spaces[k].in)); l.sg = new Float32Array(SPACES.length).fill(-1); for (const s of l.sends) l.lp.connect(s); } if (walls) { l.w = this.gain(walls, this.walls.in); l.lp.connect(l.w); } this.layers.set(id, l); return l;
  }
  // level in dBFS (steady loudness), as heard at the ear. Call it every update, unheard ones cost nothing
  set(l, T, level, rate = 1, f = 20000, x, y, z, glide = .08) {
    const B = this.bank.beds?.get(l.loop); if (B) return this.#bed(l, B, T, level, rate, f, x, y, z, glide); const L = this.bank.loops.get(l.loop); if (!L) { this.missing.add(l.loop); return; } l.level = level;
    if (level < -72) { if (l.on) { if (l.amp) { l.g.gain.setTargetAtTime(0, T, .1); l.amp = 0; } l.quiet ||= T; if (T - l.quiet > 2) { for (const s of l.src) try { s.stop(T); } catch { } l.src.length = 0; l.on = false; } } else if (L.lazy && L.buf && T - L.used > (this.bank.keep || 90)) this.bank.free(l.loop); return; }
    L.used = T; l.quiet = 0; if (!L.buf) { this.bank.want(l.loop); return; }
    if (!l.on) { l.on = true; l.amp = -1; l.r = -1; for (let i = 0; i < (l.twin ? 2 : 1); i++) { const s = this.ac.createBufferSource(); s.buffer = L.buf; s.loop = true; s.loopStart = L.a; s.loopEnd = L.b; s.playbackRate.value = rate * (i ? .943 : 1); if (i) { const p = this.ac.createDelay(.05); p.delayTime.value = .011; s.connect(p); p.connect(l.g); } else s.connect(l.g); s.onended = () => s.disconnect(); s.start(T, L.a + this.rnd() * L.dur); l.src.push(s); } }
    const a = db(level + 20 + L.g - (l.twin ? 3 : 0)); if (Math.abs(a - l.amp) > l.amp * .01) { l.g.gain.setTargetAtTime(a, T, glide); l.amp = a; } if (Math.abs(rate - l.r) > .002) { for (let i = 0; i < l.src.length; i++) l.src[i].playbackRate.setTargetAtTime(rate * (i ? .943 : 1), T, .06); l.r = rate; } if (Math.abs(f - l.fnow) > l.fnow * .02) { l.lp.frequency.setTargetAtTime(f, T, glide); l.fnow = f; }
    this.#where(l, T, x, y, z);
  }
  #where(l, T, x, y, z) {
    if (l.point && x !== undefined) { this.seen(x, y, z); l.pan.positionX.setTargetAtTime(this.p[0], T, .03); l.pan.positionY.setTargetAtTime(this.p[1], T, .03); l.pan.positionZ.setTargetAtTime(this.p[2], T, .03); }
    if (l.sends) for (let k = 0; k < SPACES.length; k++) { const g = db(WET[SPACES[k]] + l.wet) * Math.sqrt(this.place[k]); if (Math.abs(g - l.sg[k]) > .004) { l.sends[k].gain.setTargetAtTime(g, T, .2); l.sg[k] = g; } }
  }
  // A long background in pieces (bank-web.js): the next piece starts to the sample where the last one ends, both run through the same .05 s and are blended there. l.left: seconds of the bed until that point, counted along with the speed
  #bed(l, B, T, level, rate, f, x, y, z, glide) {
    l.level = level; const FADE = .05, TAU = .06, end = s => { try { s.stop(T); } catch { } };
    if (level < -72) { if (l.on) { if (l.amp) { l.g.gain.setTargetAtTime(0, T, .1); l.amp = 0; } l.quiet ||= T; if (T - l.quiet > 2) { l.src.forEach(end); l.src.length = 0; l.on = false; l.next = null; } } return; } l.quiet = 0;
    if (!l.on) { l.on = true; l.amp = l.fnow = -1; l.r = l.from = rate; l.left = 0; l.was = T; l.next = null; l.n = this.rnd() * B.parts.length | 0; }
    { const d = Math.max(0, T - l.was), e = Math.exp(-d / TAU); l.left -= l.r * d + (l.from - l.r) * TAU * (1 - e); l.from = l.r + (l.from - l.r) * e; l.was = T; } if (Math.abs(rate - l.r) > .002) { l.r = rate; for (const s of l.src) s.playbackRate.setTargetAtTime(rate, T, TAU); }
    const to = (l.left - (l.from - l.r) * TAU) / l.r; if (!l.next && to < 4) { const n = l.next = { i: l.n, buf: null }; this.bank.piece(B, n.i).then(b => { n.buf = b; }, () => { setTimeout(() => { if (l.next === n) l.next = null; }, 3000); }); }
    if (l.next?.buf && to < 1) {
      const buf = l.next.buf, dur = B.parts[l.next.i][3], old = l.src.at(-1), late = Math.max(0, -to), at = Math.ceil((T + Math.max(0, to)) * this.ac.sampleRate - .01) / this.ac.sampleRate, s = this.ac.createBufferSource(), g = this.gain(0, l.g), gone = !old || late > .02; s.buffer = buf; s.playbackRate.value = l.from; if (l.from !== l.r) s.playbackRate.setTargetAtTime(l.r, T, TAU); s.fade = g; s.connect(g); s.onended = () => { s.disconnect(); g.disconnect(); const i = l.src.indexOf(s); if (i >= 0) l.src.splice(i, 1); };
      g.gain.setValueAtTime(0, at); g.gain.linearRampToValueAtTime(1, at + FADE); s.start(at); if (old) { old.fade.gain.setValueAtTime(1, at); old.fade.gain.linearRampToValueAtTime(0, at + FADE); old.stop(at + FADE + .01); } l.src.push(s); l.left = gone ? dur + (at - T) * l.r : l.left + dur; l.n = (l.next.i + 1) % B.parts.length; l.next = null;
    }
    const a = db(level + 20 + B.g); if (Math.abs(a - l.amp) > l.amp * .01) { l.g.gain.setTargetAtTime(a, T, glide); l.amp = a; } if (Math.abs(f - l.fnow) > l.fnow * .02) { l.lp.frequency.setTargetAtTime(f, T, glide); l.fnow = f; } this.#where(l, T, x, y, z);
  }
  // Once per picture. T: time of the audio clock this picture belongs to
  update(T, s, dt) {
    this.T = T; this.bank.tidy?.(T); this.loud += (-34 - this.loud) * (1 - Math.exp(-dt / .7)); this.setEar(s.ear); let sum = 0; for (let k = 0; k < SPACES.length; k++) sum += s.place[k]; const q = 1 - Math.exp(-dt / .35); for (let k = 0; k < SPACES.length; k++) this.place[k] += (s.place[k] / (sum || 1) - this.place[k]) * q;
    if (T < this.nextMove) return; this.nextMove = T + .033;
    for (const v of this.voices) if (v.free && v.end > T + .05 && T > v.start) { const d = this.seen(v.x, v.y, v.z), f = 20 * v.roll * Math.log10(Math.max(d, v.near * .6) / v.near); v.pan.positionX.setTargetAtTime(this.p[0], T, .02); v.pan.positionY.setTargetAtTime(this.p[1], T, .02); v.pan.positionZ.setTargetAtTime(this.p[2], T, .02); v.d.gain.setTargetAtTime(db(-f - 9 * v.blocked), T, .03); }
    // a space is heard as far as the ear is in it. From outside it still answers, weaker
    for (let k = 0; k < SPACES.length; k++) this.spaces[SPACES[k]].out.gain.setTargetAtTime(Math.max(Math.sqrt(this.place[k]), k > 1 ? .3 : .15), T, .15); this.spaces.long.out.gain.setTargetAtTime(Math.max(Math.sqrt(this.place[2]), .25), T, .15);
    // shell of the car: 0 outside, 1 sealed in
    const seal = this.seal = s.seal || 0; this.shell.frequency.setTargetAtTime(20000 * Math.pow(.05, seal), T, .05); this.shellG.gain.setTargetAtTime(db(-10 * seal), T, .05); this.carShell.gain.setTargetAtTime(-15 * seal, T, .05); this.bus.in.gain.setTargetAtTime(s.inside ?? 0, T, .06);
    this.walls.update(T, s.walls, 1 - .8 * seal);
  }
  dip(T, d, hold, back = .25) { const g = this.duck.gain; g.cancelScheduledValues(T); g.setTargetAtTime(db(d), T, .008); g.setTargetAtTime(1, T + hold, back); }
  active() { let n = 0; for (const v of this.voices) if (v.end > this.T) n++; return n; }
}
