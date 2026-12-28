// The film set: what the pictures need and no part has brought into the game yet. Only with ?film, and every piece steps aside as soon as the real part is there. &noset leaves it out, &noset=road,smoke leaves these out. Crates and cones stand on the road only for a take (&reel).
import { newRoad } from './road.js'; import { tyreSmoke } from './smoke.js'; import { looseThings } from './things.js';
export async function dress(ctx) {
  const g = window.G?.game?.g, q = ctx.query, no = q.get('noset'); if (!ctx.film || !ctx.view || !g || no === '') return; const left = new Set((no || '').split(',')), S = g.part.set = {};
  const put = async (name, stands, make) => { if (stands || left.has(name)) return; try { S[name] = await make(g); } catch (e) { g.warn('film set, ' + name, e); } };
  await put('road', g.real.world || !g.real.road || !g.real.light, newRoad);
  await put('smoke', g.real.effects || !g.real.light, tyreSmoke);
  await put('things', g.real.effects || g.real.world || !q.has('reel'), looseThings);
  ctx.parts.set = { name: 'set', update(dt) {
    if (!S.rays && window.G.game.ready) { S.rays = true; const l = g.part.light?.air?.list; if (l && !g.real.world && !left.has('rays')) for (let i = l.length - 1; i >= 0; i--) if (l[i].radius < .5) l.splice(i, 1); }      // thin rays without a gap to come from look like scratches on the lens
    for (const k in S) try { S[k]?.update?.(dt); } catch (e) { g.warn('film set, ' + k, e); S[k].update = null; }
  } };
}
