// The sounds while playing (public/sound/web, made by tools/sound/web-packs.mjs and web-motor.mjs). Same face as bank.js, which stays for the film: shots, loops, irs, load, want, free. Here only small files come before the start,
// a sound is unpacked when it is first needed and forgotten when others need the room, and the long backgrounds run through in pieces of about 6 s (engine.js, #bed) instead of lying unpacked as a whole (249 MB).
import { get, raise } from '../shared/files.js';
const LEAD = .1, RANK = { first: 3, more: 6, rare: 7 }, WARM = 'step_concrete_walk step_concrete_run step_road_walk step_road_run cloth leather breath_calm door_open door_shut door_shut_in gate_click shifter engine_start joint'.split(' ');
export class WebBank {
  web = true;
  // room: bytes of unpacked single sounds that may lie about (the steady loops that sound come on top, they cannot be let go). short: only the first dozen seconds of sounds with many long takes
  constructor(ac, { base = '/sound/', room = 90e6, short = false } = {}) { this.ac = ac; this.base = base; this.room = room; this.short = short; this.keep = 45; this.shots = new Map(); this.loops = new Map(); this.beds = new Map(); this.irs = new Map(); this.files = {}; this.bytes = 0; this.index = null; this.next = 0; this.busy = 0; this.lost = new Set(); this.trouble = null; }
  file(f, rank = RANK[f] ?? 6.5) { return this.files[f] ||= get(`${this.base}web/${f}.bin`, { rank, size: this.index.sizes[f + '.bin'] }).catch(e => { this.lost.add(f); setTimeout(() => this.#again(f), 5000); this.trouble?.('file ' + f, e); throw e; }); }
  // a file that did not arrive is asked for again after 5 s at the earliest, by whoever needs it then
  #again(f) { if (this.lost.delete(f)) delete this.files[f]; }
  async open() {
    if (this.index) return this; const X = this.index = await get(this.base + 'web/index.json', { as: 'json', rank: 2 });
    for (const k in X.sounds) { const S = X.sounds[k], v = this.short ? S.v.filter(x => !x[4]) : S.v; this.shots.set(k, { name: k, f: S.f, parts: S.parts.slice(0, v.at(-1)[4] + 1), v, bufs: null, busy: null, used: 0, size: 0 }); }
    for (const k in X.loops) { const L = X.loops[k]; this.loops.set(k, { name: k, f: L.f, at: L.at, buf: null, busy: null, dur: L.dur, g: L.g, a: LEAD, b: LEAD + L.dur, used: 0, lazy: true, size: 0 }); } for (const k in X.beds) this.beds.set(k, { name: k, ...X.beds[k] }); return this;
  }
  #size(b) { return b.length * b.numberOfChannels * 4; }
  async #unpack(f, [at, n]) { this.busy++; try { const p = this.file(f); if (f === 'more' || f === 'rare') raise(`${this.base}web/${f}.bin`, 2); const b = await p; return await this.ac.decodeAudioData(b.slice(at, at + n)); } finally { this.busy--; } }
  // The end of an echo that nobody hears stays away: what comes after the point where only a hundred thousandth of its strength (-50 dB) is left, with little memory a ten thousandth. Chrome needs 14 MB of memory for every second of every echo: 9.7 or 6.2 s instead of 18 s for the seven of them, 116 or 165 MB less. The echo itself lies 11 to 25 dB below its sound
  #heard(b) {
    const n = b.length, D = Array.from({ length: b.numberOfChannels }, (_, c) => b.getChannelData(c)); let all = 0, end = 0, i = n; for (const d of D) for (let k = 0; k < n; k++) all += d[k] * d[k]; while (i > 0 && end < all * (this.short ? 1e-4 : 1e-5)) { i--; for (const d of D) end += d[i] * d[i]; }
    const m = Math.min(n, i + 2880), o = this.ac.createBuffer(D.length, m, b.sampleRate); D.forEach((d, c) => { const e = o.getChannelData(c); e.set(d.subarray(0, m)); for (let k = i; k < m; k++) e[k] *= .5 + .5 * Math.cos(Math.PI * (k - i) / (m - i)); }); return o;
  }
  // the old pack names are known here too: 'rooms' waits for the echoes, everything else for the sounds of the start
  async load(name) {
    if (name === 'men' || name === 'fight' || name === 'flood' || name === 'gun') return; const X = this.index;
    if (name === 'rooms') return this.rooms ||= Promise.all(Object.entries(X.irs).map(async ([k, r]) => { const b = this.#heard(await this.#unpack(r.f, r.at)); for (let c = 0; c < b.numberOfChannels; c++) { const d = b.getChannelData(c); for (let i = 0; i < d.length; i++) d[i] *= r.k; } this.irs.set(k, b); this.bytes += this.#size(b); })).catch(e => { this.rooms = null; throw e; });
    return this.start ||= (async () => { await this.file('first'); this.file('more').catch(() => {}); for (const n of WARM) this.fetch(this.shots.get(n)).catch(() => {}); })().catch(e => { this.start = null; throw e; });
  }
  // a new clock after the sound died: it begins at 0 again
  anew() { this.next = 0; for (const f of [...this.lost]) this.#again(f); for (const s of this.shots.values()) s.used = 0; }
  here(s) { return !!s.bufs; }
  fetch(s) { return s.bufs ? Promise.resolve(s) : s.busy ||= Promise.all(s.parts.map(p => this.#unpack(s.f, p))).then(b => { s.bufs = b; s.size = b.reduce((a, x) => a + this.#size(x), 0); this.bytes += s.size; s.used = this.ac.currentTime; return s; }).finally(() => { s.busy = null; }); }
  want(k) { const l = this.loops.get(k); if (!l) return Promise.resolve(null); if (l.buf) return Promise.resolve(l); return l.busy ||= this.#unpack(l.f, l.at).then(b => { l.buf = b; l.size = this.#size(b); this.bytes += l.size; return l; }).catch(() => new Promise(k => setTimeout(k, 5000, null))).finally(() => { l.busy = null; }); }
  free(k) { const l = this.loops.get(k); if (l?.buf) { this.bytes -= l.size; l.buf = null; } }
  // piece i of a long background
  piece(b, i) { return this.#unpack('bed-' + b.name, b.parts[i]); }
  // forgets what has not been heard for longest. A sound that still runs keeps its own hold on the numbers
  tidy(T) { if (T < this.next) return; this.next = T + 2; let n = 0; for (const s of this.shots.values()) n += s.bufs ? s.size : 0; while (n > this.room) { let old = null; for (const s of this.shots.values()) if (s.bufs && T - s.used > 6 && (!old || s.used < old.used)) old = s; if (!old) return; old.bufs = null; n -= old.size; this.bytes -= old.size; } }
}
