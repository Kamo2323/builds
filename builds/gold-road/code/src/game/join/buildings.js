// Towers, parking tower, mall, flood gates (src/buildings, docs/buildings.md). Owner: the builder of the buildings. On the test road the real towers take the place of the grey boxes of src/plants/stage.js
import { create as skyline } from '../../buildings/skyline.js'; import { solids, leaves } from '../../buildings/solid.js'; import { backdrop, bank } from '../../buildings/backdrop.js';
// film: towers west and north too, so the look back over the lap has a skyline and no edge
const FILM_CITY = [{ at: [-1250, -120], radius: 540, count: 80, height: [40, 180], y: .9, seed: 21 }, { at: [-450, -1080], radius: 560, count: 90, height: [40, 200], y: .9, seed: 27 }, { at: [-1250, 1020], radius: 420, count: 45, height: [30, 140], y: 2, seed: 33 }];
export default { name: 'buildings', order: 40, needs: ['light'],
  async create(g) {
    if (g.map) { const S = await g.add(skyline, { api: g.map, light: g.part.light, ...(g.ctx.film && !/[?&]nowild/.test(location.search) && g.map.map.far?.city ? { far: [...g.map.map.far.city, ...FILM_CITY] } : {}) }); g.solid('towers', solids(S, g.map.map)); gateBodies(g, S); return S; }                              // the real map: g.map = prepare(json) from join/world.js, all its towers and the far city
    const boxes = []; g.scene.traverse(o => { if (o.isInstancedMesh && o.count === 40 && o.geometry.type === 'BoxGeometry') boxes.push(o); });
    const eyes = []; for (let s = -20; s < 190; s += 15) eyes.push(g.path.at(s).p); const S = await g.add(skyline, { towers: backdrop(g.path), eyes, woods: bank(g.path), light: g.part.light }); for (const b of boxes) b.removeFromParent(); return S;
  },
};
// the leaf of a flood gate is firm and moves with S.gates[id].set(0..1)
function gateBodies(g, S) { const w = g.core?.world; if (!w?.addBody) return; const b = leaves(g.map.map.gates || []).map(l => ({ l, body: w.addBody({ shape: { box: l.half.map(v => v * 2) }, kinematic: true, at: l.at, turn: [0, Math.sin(l.heading / 2), 0, Math.cos(l.heading / 2)], surface: 'metal' }) })); g.core.on('step', () => { for (const { l, body } of b) body.moveTo(l.at[0], l.at[1] + (S.gates[l.id]?.open || 0) * l.lift, l.at[2], 0, Math.sin(l.heading / 2), 0, Math.cos(l.heading / 2)); }); }
