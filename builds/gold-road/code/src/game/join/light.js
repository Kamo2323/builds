// Light, sky, sun, air (src/light, docs/light.md). Owner: the builder of the light.
import { create as makeLight } from '../../light/index.js'; import { bleach } from '../../light/standin.js'; const FAR = 1e6;
// single thin rays in the open: tried four ways, at phone size they read as a smudge on the lens. L.air.rays stays for places that are really dark (under decks)
const GAPS = [];
// broken leaf shade on the road from crowns behind the camera (src/light/shade.js): metres along the road, right of its middle, radius of the crown. In groups, with open sun between them
const SHADE = [[-19, 1.5, 4.8], [-12, -2.5, 4.2], [4, 2.4, 4.4], [10, -1.8, 5.0], [31, 2.6, 4.6], [38, -.8, 5.2], [46, 2.9, 3.8], [63, -2.2, 4.8], [70, 2.2, 5.0], [89, 2.8, 4.4], [96, -1.0, 5.2], [105, 2.4, 4.2], [150, 2.0, 5.0], [158, -1.8, 4.6], [177, 2.4, 4.8],
  [-14, -10, 4.0], [7, -10.5, 3.8], [19, -9.6, 3.4], [33, -11, 4.0], [54, -10, 4.2], [66, -10.8, 3.6], [81, -11, 4.0], [101, -9.8, 4.2], [117, -10, 4.4], [130, -11, 3.6], [140, -10.5, 3.8], [154, -9.8, 4.2], [168, -10, 4.0], [183, -10.6, 4.0]];      // these fall on the flower wall: dark depth between its sunny parts
export default { name: 'light', order: 10,
  async create(g) { const L = await g.add(makeLight); L.points.lo0.value.set(FAR, FAR, FAR, 1); L.points.lo1.value.set(FAR, FAR, FAR, 1); return L; },      // no baked points for this road yet: only open sky and warm ground
  ready(g) {
    const L = g.part.light, F = g.part.plants?.field;
    if (L?.trees && g.path && !g.map) { SHADE.forEach(([s, d, R], i) => { const f = g.path.at(s); const wall = d < -7, e = wall ? d - 2 : d; L.trees.over([0, 1, 2].map(k => f.p[k] + f.r[k] * e), wall ? R * 1.1 : R, { height: 8 + i * 5 % 4, seed: 7 + i, dense: wall ? 3.6 : 1 }); }); L.trees.done(); }
    if (L?.trees && g.map?.loop) L.trees.along(s => g.map.loop.at(s), 440, 866, { half: 4.6, wall: 5.6 }).done();      // the map: the opening on the pink road
    if (L && !g.map && !g.real.world) L.street = bleach(g.scene);
    if (L?.shadows?.movers) L.shadows.who = () => { const p = g.core.player; return [g.part.car?.group, g.part.her?.body || g.part.her?.group, !!p?.vehicle || p?.state === 'drive']; };      // playing: these two throw their shadow from pictures of their own (src/light/shadows.js)
    if (!g.map) g.part.buildings?.group?.traverse(o => { o.userData.far = true; });      // towers 200 m away: only the widest sun ring needs them, never the sky's shade
    if (!g.ctx.film) return;
    const real = g.part.paint?.cube?.real; if (real?.hide && L?.trees?.meshes) L.trees.mirrored(real);      // the paint mirrors the crowns too
    if (L?.air && g.path && g.span && !g.map) for (const [s, d, wide, seed] of GAPS) { const f = g.path.at(s); L.air.rays([0, 1, 2].map(k => f.p[k] + f.r[k] * d), { wide, seed, strength: .45 }); }
    if (L?.air && g.map) L.air.holes(g.map);
    if (L?.skyShade && F) L.skyShade.addField(F);      // film: flowers and leaves shade the sky and send pink light back
  },
  plain(g) { g.scene.add(g.ctx.hemi); g.scene.backgroundNode = null; return null; },                                                                       // the plain sun and sky of ctx.js. The road then draws its own dome
};
