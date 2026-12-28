// Loads the packed sounds of public/sound/ (made by tools/sound/build.py). One shots sit together in one long buffer per pack, loops have a buffer each and are decoded when first needed.
const LEAD = .1;                                        // every loop file has a tenth of a second more at both ends
export class Bank {
  constructor(ac, base = '/sound/') { this.ac = ac; this.base = base; this.shots = new Map(); this.loops = new Map(); this.irs = new Map(); this.bytes = 0; this.got = new Set(); this.index = null; }
  async open() { const r = await fetch(this.base + 'index.json'); if (!r.ok) throw new Error('sound: public/sound/index.json is missing. Run: python tools/sound/build.py'); this.index = await r.json(); return this; }
  async load(name) {
    if (this.got.has(name)) return; this.got.add(name); const I = this.index[name]; if (!I) { console.warn(`sound: pack "${name}" is not built`); return; } let blobs;
    if (I.files) blobs = await Promise.all(I.files.map(async f => (await fetch(this.base + f)).arrayBuffer()));
    else { const b = await (await fetch(this.base + name + '.bin')).arrayBuffer(); blobs = I.blobs.map(([p, n]) => () => b.slice(p, p + n)); }
    const take = i => typeof blobs[i] === 'function' ? blobs[i]() : blobs[i].slice(0), jobs = [];
    if (I.sprite != null) jobs.push(this.ac.decodeAudioData(take(I.sprite)).then(buf => { this.#count(buf); for (const k in I.sounds) this.shots.set(k, { buf, v: I.sounds[k] }); }));
    for (const k in I.loops || {}) { const L = I.loops[k]; this.loops.set(k, { name: k, take: () => take(L.blob), buf: null, busy: null, dur: L.dur, g: L.g, a: LEAD, b: LEAD + L.dur, used: 0, lazy: name === 'beds' }); if (name !== 'beds') jobs.push(this.want(k)); }
    for (const k in I.irs || {}) jobs.push(this.ac.decodeAudioData(take(I.irs[k].blob)).then(buf => { for (let c = 0; c < buf.numberOfChannels; c++) { const d = buf.getChannelData(c); for (let i = 0; i < d.length; i++) d[i] *= I.irs[k].k; } this.irs.set(k, buf); this.#count(buf); }));
    await Promise.all(jobs);
  }
  #count(b, s = 1) { this.bytes += s * b.length * b.numberOfChannels * 4; }
  want(k) { const l = this.loops.get(k); if (!l) return Promise.resolve(null); if (l.buf) return Promise.resolve(l); return l.busy ||= this.ac.decodeAudioData(l.take()).then(b => { l.buf = b; l.busy = null; this.#count(b); return l; }); }
  free(k) { const l = this.loops.get(k); if (l?.buf && l.lazy) { this.#count(l.buf, -1); l.buf = null; } }
}
