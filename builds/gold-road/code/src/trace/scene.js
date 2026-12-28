// What of the game's scene the rays meet, and in which colour. Colours are the mean of the real surface, linear. A spot the camera or the car's mirror cube sees takes its true light from there, so these only fill gaps.
import { cells } from './sprigs.js'; void cells;
const under = (o, root) => { for (let p = o; p; p = p.parent) if (p === root) return true; return false; };
const COLOURS = [[/road|asphalt/i, [.20, .193, .187]], [/bark|stem|twig/i, [.12, .10, .08]], [/cane/i, [.11, .08, .05]], [/skin|mantle/i, [.018, .026, .010]], [/crate|wood|board/i, [.40, .27, .15]], [/cone|plastic/i, [.75, .16, .03]]];
export function colourOf(o, m) {
  const name = (o.name || '') + ' ' + (m?.name || ''); if (o.userData.rayColour) return o.userData.rayColour; for (const [re, c] of COLOURS) if (re.test(name)) return c; if (m?.isLeafMaterial || m?.leaf) return [.018, .026, .010]; if ((m?.metalness ?? 0) > .5) return [.34, .35, .36];
  const c = m?.color; if (c && (c.r < .99 || c.g < .99 || c.b < .99)) return [c.r, c.g, c.b]; return m?.colorNode ? [.27, .26, .24] : [.3, .3, .3];
}
// fruit and boards have their colour in one number per copy (src/frame/set/things.js)
const tone = o => { const A = o.geometry.attributes.iT, mix = (a, b, k) => a.map((x, i) => x + (b[i] - x) * k); if (!A) return null; return /fruit/.test(o.name) ? i => { const k = A.getX(i); return k > .71 ? [.86, .58, .035] : mix([.82, .22, .014], [.89, .34, .02], k / .7); } : i => mix([.27, .18, .10], [.52, .37, .21], A.getX(i) * .5 + .3); };
// only: { at: [x, z], r } takes what stands within r metres (a long map: src/game/join/trace.js around())
export function gather(g, world, only = null) {
  const { scene, part } = g, still = [], bodies = [], car = part.car?.group, her = part.her?.group, loose = scene.children.find(o => o.name === 'loose things'), field = part.plants.field, views = new Set(field.views.flatMap(v => v.meshes)); world.colours = colourOf; scene.updateMatrixWorld(true);
  scene.traverse(o => {
    if (!o.isMesh || !o.geometry?.attributes.position || views.has(o) || o.geometry.indirect || o.geometry.isInstancedBufferGeometry) return; const m = Array.isArray(o.material) ? o.material[0] : o.material; if (car && under(o, car) || loose && under(o, loose) || o.userData.far || o.userData.noRays || o.userData.cold) return;
    if (o.isSkinnedMesh) { bodies.push(o); return; } if (her && under(o, her)) return; for (let p = o; p; p = p.parent) if (!p.visible) return; if (!m || m.transparent || m.isSky || m.isMeshBasicNodeMaterial || !o.castShadow && !o.receiveShadow) return;
    still.push(o);
  });
  const near = []; if (g.path && !g.map) for (let s = g.span[0] - 10; s < g.span[1] + 10; s += 8) near.push(g.path.at(s).p); const wanted = only ? (p, r) => Math.hypot(p.x - only.at[0], p.z - only.at[1]) < only.r + r : near.length ? (p, r) => near.some(q => Math.hypot(p.x - q[0], p.z - q[2]) < 45 + r) : null;
  world.solids(still, wanted); if (part.paint?.shapes) world.car(part.paint.shapes); for (const o of bodies) world.skinned(o); if (loose) for (const o of loose.children) if (o.isInstancedMesh) world.flock(o, tone(o)); else if (o.isMesh) { const p = world.moves('loose', [o], o); if (p) p.when = o; } world.plants(field, only ? { wanted: (x, y, z) => Math.hypot(x - only.at[0], z - only.at[1]) < only.r } : {}); world.done(); world.still = still.length; world.bodies = bodies.length; return world;
}
