// What wheels, boots and the camera feel of the world. No drawing, runs in Node too: tools/world/lap.mjs
import { build } from '../map/solids.js'; import { edges, edgeFaces, shoulders, kerbs, lanes } from './edge.js';
const KEEP = new Set(['road', 'deck', 'spiral', 'land', 'basin', 'wall', 'river', 'way']);
export function firmShapes(api, S = build(api, {})) {
  const firm = new Map(); for (const b of Object.values(S.bags)) { if (!b.count || b.name === 'skin' || b.name === 'glass') continue; const d = b.done(), s = b.name === 'asphalt' ? 'road' : b.name === 'grass' || b.name === 'mud' ? 'earth' : 'concrete';
    for (let i = 0; i < d.own.length; i++) { const t = S.tags[d.own[i]]; if (!KEEP.has(t.kind) || t.part === 'rail') continue; const j = i * 9, f = Math.floor(d.position[j] / 192) + ',' + Math.floor(d.position[j + 2] / 192) + ',' + s; let h = firm.get(f); if (!h) firm.set(f, h = { surface: s, P: [] }); for (let q = 0; q < 9; q++) h.P.push(d.position[j + q]); } }
  return [...firm.values()].map(h => ({ positions: new Float32Array(h.P), index: null, surface: h.surface, thin: false }));
}
// film: true leaves out the guide beside the jade street, the takes were driven without it
export const firmOnly = (api, E = edges(api), S = build(api, {}), { film = false } = {}) => [['ground', firmShapes(api, S)], ['edges', edgeFaces(E)], ['shoulders', [{ positions: shoulders(E), index: null, surface: 'concrete', thin: false }]], ['kerbs', [{ positions: kerbs(E, clearOf(S)).solid, index: null, surface: 'concrete', thin: true }]], ...(film ? [] : [['lanes', [{ positions: lanes(E, S.report.piers), index: null, surface: 'concrete', thin: 'car' }]]])];
// no kerb where a pillar stands
export const clearOf = S => { const l = S.report.piers.filter(p => p.foot < 0 && p.top > 1); return (x, z) => l.every(p => Math.hypot(p.x - x, p.z - z) > p.half + .7); };
