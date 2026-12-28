// The water, floods and gates (src/water, docs/water.md). Owner: the builder of the water. It appears by itself as soon as join/world.js sets g.map = prepare(json) and its solid meshes stand in g.scene (castShadow true, closed shapes): the basins, the river and the depth under every spot are read from there.
import { mapWater } from '../../water/map.js'; import { herInWater } from '../../water/her.js'; import { L } from '../../shared/level.js';
// Wet edges and light nets only where the water is: jade hall and river, unless a mesh names others in userData.basins. userData.dry: never wet
function wet(W, g) { const seen = new Map(); g.scene.traverse(q => { if (!q.isMesh || q.userData.water || q.userData.dry || !q.castShadow) return; const ids = q.userData.basins || ['jade', 'river']; for (const mat of [].concat(q.material)) if (mat.isMeshStandardMaterial || mat.isMeshStandardNodeMaterial || mat.isMeshPhysicalNodeMaterial) { let s = seen.get(mat); if (!s) seen.set(mat, s = new Set()); for (const p of W.parts) if (ids.includes(p.id)) s.add(p); } }); for (const [mat, s] of seen) for (const p of s) p.wetten(mat); }
export default { name: 'water', order: 50, needs: ['light'],
  skip: g => !g.map || !g.real.world,                  // the test road has no water
  async create(g) {
    const W = await mapWater(g.ctx, g.map, { light: g.part.light, only: g.q.get('basins')?.split(',') || ['jade', 'river', 'pool'] }), { core } = g; wet(W, g);      // three basins on the lap: every lit material pays pictures for each of them, six are more than the card allows (48)
    core.world.setWater?.((x, y, z, flow) => { const p = W.at(x, z); if (!p || p.depthAt(x, z) < .01) return -Infinity; const h = p.heightAt(x, z); if (y > h + 1) return -Infinity; p.flowAt(x, z, flow); return h; });
    core.events.on?.('foot_down', e => { if (e.depth > .012) W.splash(e.x, e.z, Math.min(1, .12 + (core.player.speed || 0) * .13), { a: .13, b: .06, yaw: core.player.yaw }); });
    // every gate that holds water back can be opened at its crank
    for (const p of W.parts) if (p.gate && p.map.dry) { const c = p.gate.crank, spot = core.use?.add?.({ kind: 'gate', text: 'Open the gate', at: [c[0], c[1] + 1, c[2]], reach: 1.4, when: () => !p.opening && p.asleep, use() { W.open(p.id); core.events.emit('gate_open', { x: p.gate.at[0], y: p.gate.at[1], z: p.gate.at[2], strength: 1, surface: 'metal' }); } }); p.spot = spot; }
    return W;
  },
  update(dt, g) {
    const W = g.part.water; if (!W.begun) { W.begun = true; W.ready(); g.ctx.again?.push(() => W.ready()); for (const n of ['car', 'her', 'men']) { const o = g.part[n]?.body || g.part[n]?.group; if (o) W.casts(o); }
      // playing: the mirrors are a third of the picture's size, so what is small or sits inside the car stays out of them (45 meshes less for each water, in every mirror)
      if (!g.ctx.film) for (const n of ['car', 'her']) (g.part[n]?.body || g.part[n]?.group)?.traverse(o => { if (o.isMesh && /^(cabin.*|seal|spring|caliper|disc|dark metal|steel|titanium|cast|edge|mouth|mesh|lamp dark|teeth|tongue|lash|brow|cornea|red lamp)$/.test(o.material.name)) for (const p of W.parts) p.hidden.push(o); }); }      // the first picture is drawn before "ready", so nothing is compiled later
    // Playing: who stays out of the mirrors. She while she sits behind dark glass, and when L.c.mirror is 0 everything that moves (then a mirror picture is so seldom that a moving thing would jump in it). Only groups without a light: one that comes or goes builds every shader again
    if (!g.ctx.film && !W.without) { const dark = n => { const o = g.part[n]?.group; if (!o) return null; let l = false; o.traverse(q => { l ||= !!q.isLight; }); return l ? null : o; }, all = ['car', 'her', 'props', 'effects'].map(dark).filter(Boolean), she = [dark('her')].filter(Boolean), none = []; W.without = () => !L.c.mirror ? all : g.core.player?.vehicle ? she : none; for (const p of W.parts) p.mirror.without = W.without; }
    if (g.vehicle?.thing) W.car(g.vehicle, dt); if (g.ctx.film) { W.she ??= herInWater(W, g) || (() => {}); W.she(dt); }
  },
  switch(on, g) { for (const p of g.part.water.parts) for (const k in p.switches) p.switches[k](on); },
};
