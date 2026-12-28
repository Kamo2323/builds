// The ground she starts on: the plants' test road (src/plants/stage.js). Goes away when join/world.js brings the real map: it gives the same four things, g.path, g.start, g.solid(...), g.mirrors.
import { road, scenery } from '../../plants/stage.js'; import { KIND } from '../../paint/index.js'; import { line, pieces, plainRoad, endBlocks, mirrored } from '../road.js';
const lay = (g, path) => {
  g.path = path; const s = +(g.q.get('s') || -8), f = path.at(s); g.start = { at: [f.p[0] + f.r[0] * 1.8, f.p[1], f.p[2] + f.r[2] * 1.8], yaw: Math.atan2(f.t[0], f.t[2]) };      // the car's place: right lane, looking down the road
  g.span = [+(g.q.get('a') || -26), +(g.q.get('b') || 184)]; g.solid('road', pieces(path)); g.scene.add(endBlocks(g.THREE, path)); g.mirrors.push({ name: 'road', data: () => mirrored(path, KIND, ...g.span) }); return { path };
};
export default { name: 'road', order: 30, skip: g => g.real.world,
  create(g) { const path = road(); scenery(g.ctx, path, g.q, !g.real.light); return lay(g, path); },
  plain(g) { const path = line(); g.scene.add(plainRoad(g.THREE, path)); return lay(g, path); },
};
