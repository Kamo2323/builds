// Reads the files made by blender/her: one .json with names and places, one .bin with the numbers.
// While playing the same lists come out of public/her/web/her.bin (4 MB instead of 27, tools/pack/shapes-her.mjs) and the pictures out of .pic files (src/shared/pictures.js). The film and &oldher in the address read the old ones.
import * as THREE from 'three/webgpu'; import { get } from '../shared/files.js'; import { unpack } from '../shared/unpack.js'; import { pictures } from '../shared/pictures.js'; import { L } from '../shared/level.js'; import { KIND, opened, lists, grow } from './dense.js';
export const small = () => !L.film && !new URLSearchParams(location.search).has('oldher');
// What does not arrive or cannot be unpacked is said once, and from then on her shapes come out of the old files, which are the same for the eye
let her = null, old = false; const kept = [], bundle = async f => { const b = await get('/her/web/' + f, { rank: 2 }), [h, from] = opened(b), back = await unpack(b, h.pieces.map(([at, n]) => [from + at, n])); return [h.packs, back]; };
// the wisps of the hair lie in random order: with little memory the first half of them is all, whoever draws them counts with .whole
const told = (what, e) => { const t = `her looks, ${what}: ${String(e?.message || e).slice(0, 300)}`, F = globalThis.G?.game?.faults; console.warn(t); if (F && !F.includes(t)) F.push(t); };
async function part(name) {
  her ||= Promise.all([bundle('her.bin'), L.mem < 2 ? bundle('hair.bin').catch(e => { told('the second half of her hair', e); return null; }) : null]).catch(e => { her = null; throw e; }); const [[P, back], more] = await her, p = P[name]; if (!p) return null; const o = lists(p, back); if (name === 'hair' && more) { grow(o, lists(more[0].hair, more[1]), Object.keys(more[0].hair.arrays)); o.whole = 0; }
  if (o.tableMove) { const m = o.tableTurn.length, T = new Float32Array(m * 4); for (let i = 0; i < m; i++) { T[i * 4] = o.tableMove[i * 3]; T[i * 4 + 1] = o.tableMove[i * 3 + 1]; T[i * 4 + 2] = o.tableMove[i * 3 + 2]; T[i * 4 + 3] = o.tableTurn[i]; } o.table = T; o.tableMove = o.tableTurn = null; } kept.push(o); return o;
}
// after the start: what lies on the card is not needed here any more
export const letGo = () => { her = null; for (const o of kept) for (const k in o) if (ArrayBuffer.isView(o[k])) o[k] = null; kept.length = 0; };
export const threePictures = async name => { const [colour, normal, data] = await pictures(['colour', 'normal', 'data'].map((k, i) => ({ name: `her/${name}-${k}`, srgb: !i, wrap: THREE.ClampToEdgeWrapping }))); return { colour, normal, data }; };
export async function loadPack(name, base = '/her/') {
  if (small() && !old) try { const o = await part(base.slice(5) + name); if (o) return o; } catch (e) { if (!old) told('the old files instead', e); old = true; }
  if (small() && name === 'rig') return get(base + 'rig.json', { as: 'json', rank: 2 });
  const [m, b] = await Promise.all(small() ? [get(base + name + '.json', { as: 'json', rank: 2 }), get(base + name + '.bin', { rank: 2 })] : [fetch(base + name + '.json').then(r => { if (!r.ok) throw new Error('Missing ' + name); return r.json(); }), fetch(base + name + '.bin').then(r => r.arrayBuffer())]), out = { ...m };
  for (const k in m.arrays) { const a = m.arrays[k]; out[k] = new KIND[a.type](b, a.at, a.shape.reduce((x, y) => x * y, 1)); } return out;
}
export async function loadPicture(url, { srgb = false, repeat = false, aniso = 8, most = 0 } = {}) {
  const r = await fetch(url); if (!r.ok) throw new Error('Missing picture ' + url); const t = new THREE.Texture(await createImageBitmap(await r.blob(), { imageOrientation: 'flipY', colorSpaceConversion: 'none', premultiplyAlpha: 'none', ...(most ? { resizeWidth: most, resizeHeight: most, resizeQuality: 'high' } : {}) }));
  t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.wrapS = t.wrapT = repeat ? THREE.RepeatWrapping : THREE.ClampToEdgeWrapping; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.generateMipmaps = true; t.anisotropy = aniso; t.flipY = false; t.needsUpdate = true; t.name = url.split('/').pop(); return t;
}
