// Traced light and mirrors for the film setting (src/trace, docs/trace.md). Owner: the builder of the trace. Still being tried: only with &trace.
import { Trace } from '../../trace/index.js'; import { gather } from '../../trace/scene.js'; import { World } from '../../trace/world.js'; import { before } from '../../frame/hooks.js';
export default { name: 'trace', order: 165, needs: ['light', 'paint', 'plants'], skip: g => !g.ctx.film || !g.q.has('trace'),
  async create(g) {
    const { light, paint, plants } = g.part, T = new Trace(g.ctx, { light, paint, plants });
    // after the film set has laid its road and crates, before the first shader is compiled
    before.push(async () => { try { const t0 = performance.now(), here = () => { const p = g.vehicle?.thing?.position || g.ctx.camera.position; return { at: [p.x, p.z], r: 220 }; }; gather(g, T.world, g.map ? here() : null); await T.init(); g.ctx.view.pre.push(view => T.light_(view)); paint.rays.other = (view, box, rays) => T.mirror_(view, box, rays); g.ctx.parts.trace = { name: 'trace', switches: T.switches, dispose: () => T.dispose() }; console.log('trace: ', JSON.stringify(T.world.counts), Math.round(performance.now() - t0), 'ms'); } catch (e) { g.warn('trace', e); } });
    // on a map of kilometres only 220 m around the car are in the rays: after a jump to another place call G.g.part.trace.around() (some seconds)
    T.around = (x, z, r = 220) => { const w = new World(g.ctx.renderer.backend.device); gather(g, w, x === undefined ? null : { at: [x, z], r }); T.swap(w); return w.counts; };
    return T;
  },
  switch(on, g) { for (const f of Object.values(g.part.trace.switches)) f(on); },
};
