// Concrete, road and steel of the world. docs/concrete.md says how to make packs for a map.
//   const city = await ctx.add(concrete, { pack: 'corner' });      city.controls.wet.value = .6      await city.solid(core.world)      const copy = await city.simple()
import * as THREE from 'three/webgpu'; import { uniform } from 'three/tsl'; import { loadConcreteTextures } from './tex.js'; import { loadPack, meshes, readHead } from './pack.js'; import { concreteMaterial, controls } from './material.js'; import { steelMaterial } from './steel.js'; import { roadMaterial } from './road.js';
export { ready } from './pack.js';
const NAMES = ['concrete', 'road', 'steel'];
export async function materials({ base = '/concrete/tex/', light = null } = {}) {            // light: { map, dir, K } as part 6 makes them, or null for no baked light
  const tex = await loadConcreteTextures(base), ctl = controls(), gain = uniform(1), M = { concrete: concreteMaterial(tex, { ctl }), road: roadMaterial(tex, { ctl }), steel: steelMaterial(tex, { ctl }) };
  if (light) { const { bakedNode } = await import('../light/cell.js'); for (const k in M) M[k].lightMapNode = bakedNode(light.map, light.dir, light.K, gain, true); } return { tex, ctl, gain, M, dispose() { tex.dispose(); for (const k in M) M[k].dispose(); } };
}
export async function create(ctx, { pack = 'corner', base = '/concrete/', light = undefined, full = false } = {}) {
  let L = null; if (light !== null) { const url = light || `${base}light/concrete-${pack}`, r = await fetch(url + '.json').catch(() => null); if (r?.ok && /json/.test(r.headers.get('content-type') || '')) { const { loadKTX } = await import('../light/ktx.js'), info = await r.json(), [map, dir] = await Promise.all([loadKTX(url + '-light.ktx2'), loadKTX(url + '-dir.ktx2')]); map.anisotropy = 4; L = { map, dir, K: info.K }; } }
  const [mat, P] = await Promise.all([materials({ base: base + 'tex/', light: L }), loadPack(`${base}${pack}.grp`)]), group = new THREE.BundleGroup(), rows = Object.fromEntries(NAMES.map(n => [n, []])); group.name = 'concrete';
  for (const m of meshes(P, mat.M, { full })) { rows[m.material.name].push(m); group.add(m); } group.static = true;
  const show = n => on => { for (const m of rows[n]) m.visible = on; group.needsUpdate = true; }, part = { name: 'concrete', group, pack: P, light: L, materials: mat.M, controls: mat.ctl, update() {},
    switches: { concrete: show('concrete'), road: show('road'), steel: show('steel'), baked(on) { mat.gain.value = on ? 1 : 0; } },
    async simple() { return simpleCopy(`${base}${pack}.sim`); }, async solid(world, cell = pack) { return world.loadCell(cell, await collision(`${base}${pack}.col`)); },
    dispose() { group.removeFromParent(); for (const m of group.children) m.geometry.dispose(); L?.map.dispose(); L?.dir.dispose(); mat.dispose(); } }; return part;
}
const small = async url => { const r = await fetch(url); if (!r.ok) throw new Error('missing ' + url); const b = await r.arrayBuffer(), u = new Uint32Array(b, 0, 2), head = JSON.parse(new TextDecoder().decode(new Uint8Array(b, 8, u[1]))), base = 8 + u[1]; return { head, at: (T, [o, n]) => new T(b, base + o, n / T.BYTES_PER_ELEMENT) }; };
// One mesh with the light already in its colours: for cube pictures, mirrors and rays. The colour is light leaving the surface, before exposure.
export async function simpleCopy(url) {
  const { head, at } = await small(url), q = at(Uint16Array, head.pos), pos = new Float32Array(head.points * 3), g = new THREE.BufferGeometry(); for (let i = 0; i < head.points; i++) for (let k = 0; k < 3; k++) pos[i * 3 + k] = q[i * 4 + k] * head.step + head.lo[k];
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('color', new THREE.Float16BufferAttribute(at(Uint16Array, head.colour), 4)); g.setIndex(new THREE.BufferAttribute(at(Uint32Array, head.index), 1)); g.computeBoundingSphere(); const m = new THREE.Mesh(g, new THREE.MeshBasicNodeMaterial({ vertexColors: true, toneMapped: false })); m.name = 'concrete simple'; m.matrixAutoUpdate = false; return m;
}
export async function collision(url) { const { head, at } = await small(url); return head.parts.map(p => ({ positions: at(Float32Array, head[p.pos]), index: at(Uint32Array, head[p.index]), surface: p.surface, thin: p.thin })); }
