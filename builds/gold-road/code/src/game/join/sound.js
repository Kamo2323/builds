// The sound (src/sound, docs/sound.md). Owner: the builder of the sound. It listens to core.events and reads the state of the game once per picture. In a film take the recorder asks part.record() and part.film() for the finished file.
import { create as makeSound } from '../../sound/index.js';
const GREEN = { pink: .9, helix: .5, colonnade: .35, giant: .5, jade: .6, causeway: .3, climb: .4, gallery: .6, ring: .5 }, PETALS = { pink: 1, helix: .55, colonnade: .15, giant: .25, jade: .2, gallery: .35, ring: .3 };      // how green a road is, how thick petals or leaves lie on it
export default { name: 'sound', order: 160,
  async create(g) {
    const S = await g.add(makeSound, { map: g.map?.map || null, music: true }), roads = g.map?.near && new Map(g.map.roads.map(r => [r.line, r.id])), road = (x, y, z) => { let b = null, e = 9; for (const h of g.map.near.find(x, z, 14)) { const d = Math.abs(h.y - y) + Math.max(0, Math.abs(h.a) - h.w / 2) * .5; if (d < e) { e = d; b = h; } } return b ? roads.get(b.line) : ''; };
    let n = 0, now = .3; S.plantsAt((x, y, z) => { if (n++ % 20 === 0) now = roads ? GREEN[road(x, y - 1.2, z)] ?? .2 : .8; return now; }); S.petalsAt((x, y, z) => roads ? PETALS[road(x, y, z)] || 0 : .9); return S;
  },
  // an opened gate: the stream at the gate, and the front that runs from there to the middle of the basin
  update(dt, g) {
    const S = g.part.sound, W = g.part.water; if (!W?.parts) return; let p = null; for (const q of W.parts) if (q.opening && q.gate) p = q;
    if (p) { const o = p.opening, c = p.gate.at, k = Math.min(1, o.t / o.seconds) * Math.min(1, 3 * Math.max(0, 1 - o.got / o.full)); if (this.last !== p) { this.last = p; let x = 0, z = 0; for (const v of p.map.outline) { x += v[0] / p.map.outline.length; z += v[1] / p.map.outline.length; } this.mid = [x, z]; } const X = this.mid[0] - c[0], Z = this.mid[1] - c[2], d = Math.hypot(X, Z) || 1, r = Math.min(d, o.t * 5) / d; this.k = k; S.jet(c[0], c[1], c[2], k); S.flood(c[0] + X * r, p.map.floor + .6, c[2] + Z * r, k * .9); }
    else if (this.k > 0) { this.k = Math.max(0, this.k - dt / 4); const f = S.state.flood, j = S.state.jet; f.size = this.k * .9; j.size = this.k; }
  },
  switch(on, g) { g.part.sound.switches.sound(on); },
};
