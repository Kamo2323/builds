// Flowers, trees, petals, wind (src/plants, docs/plants.md). Owner: the builder of the plants. What grows where: src/plants/planting.js, saved by src/plants/tools/grow.mjs. A real map: join/world.js sets g.map = prepare(json) of src/map/format.js, then the plants of the whole map come from public/plants/grown/final.
import { create as makePlants } from '../../plants/index.js'; import * as THREE from 'three/webgpu';
const push = { pos: new THREE.Vector3(), vel: new THREE.Vector3(), along: new THREE.Vector3(0, 0, 1), half: [2.2, .6, .95] }, away = new THREE.Vector3(0, -99, 0), none = new THREE.Vector3();
export default { name: 'plants', order: 60,
  async create(g) {
    const P = await g.add(makePlants, { field: { max: 1400000, maxBend: 40000, film: g.ctx.film }, plan: g.map ? { name: g.map.name || 'final', map: g.map } : { name: 'road', path: g.path, span: g.span }, fresh: g.q.has('grow'), near: g.start && !g.q.has('allplants') ? [g.start.at[0], g.start.at[2]] : null }); P.car(push); return P;
  },
  // the start only has what stands round the car, the rest comes while he plays. Tests that jump about wait for G.pictures.whole()
  ready(g) { const p = g.part.plants, G = globalThis.G, w = G?.pictures?.whole; if (!p?.whole) return; const rest = p.whole(); rest.catch(e => g.warn('plants, pieces', e)); if (w) G.pictures.whole = async () => { await rest; return w(); }; },
  update(dt, g) {                                    // car and her push canes and lift petals
    const p = g.core.player, t = g.vehicle.thing, inside = p.state === 'drive', P = g.part.plants; push.pos.copy(t.position); push.pos.y += .55; push.vel.set(t.velocity.x, t.velocity.y, t.velocity.z); push.along.set(0, 0, 1).applyQuaternion(t.quaternion); P.body(2, inside ? away : p.position, inside ? .01 : .6, inside ? none : p.velocity);
  },
  switch(on, g) { for (const f of Object.values(g.part.plants.switches)) f(on); },
};
