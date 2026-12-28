// Tyre smoke, dust, spray, sparks, tyre marks, pigeons (src/effects/index.js, docs/effects.md). Loose things are in props.js. Owner: the builder of the effects.
import { Effects } from '../../effects/index.js';
export default { name: 'effects', order: 150, needs: ['light'],
  create(g) { const E = new Effects(g, { film: !!g.ctx.film }); if (g.part.props) g.part.props.fx = E; return E; },
  ready(g) { const E = g.part.effects; if (g.part.props?.S) E.birds.place(g.part.props.S.birds); E.on = true; },
  update(dt, g) { const E = g.part.effects; if (E.on && !E.off) E.update(dt); },
  switch(on, g) { const E = g.part.effects; E.off = !on; for (const o of [E.smoke.mesh, E.smoke.under, E.streaks.mesh, E.marks.mesh, E.birds.mesh]) o.visible = on; },
};
