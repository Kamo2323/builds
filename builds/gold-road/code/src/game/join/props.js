// Loose things along the whole lap: stalls, fruit crates, parasols, scooters, cones, lanterns ... that fly, break and stand there again next lap (src/effects/things.js, places.js, docs/effects.md). Owner: the builder of the effects.
import { loadThings } from '../../effects/pack.js'; import { Herd } from '../../effects/herd.js'; import { Things } from '../../effects/things.js'; import { places } from '../../effects/places.js'; import { Hang } from '../../effects/hang.js'; import { gentle } from '../../effects/gentle.js';
export default { name: 'props', order: 70, needs: ['light', 'world'],
  async create(g) {
    const film = !!g.ctx.film, pack = await loadThings('/effects/', { full: film }), herd = new Herd(pack, { film, max: film ? 3600 : 1300, sun: g.part.light?.sunColour }), T = new Things(g, herd, { film }), H = T.hang = new Hang(g, T); T.soft = gentle(g.core); T.group = herd.mesh; g.scene.add(herd.mesh); herd.begin(g.ctx.camera); herd.end(); return T;
  },
  ready(g) { const T = g.part.props; T.S = places(g, T, T.hang, { more: true }); T.on = true; console.log('things', T.S.count, 'left out', T.S.left, 'hanging', T.hang.list.length, 'birds', T.S.birds.length); },      // the world is firm now
  update(dt, g) { const T = g.part.props; if (!T.on || T.off) return; g.ctx.camera.updateMatrixWorld(); T.update(dt, g.ctx.camera); },
  switch(on, g) { g.part.props.off = !on; g.part.props.herd.mesh.visible = on; },
};
