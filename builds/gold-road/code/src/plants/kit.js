// Loads the sprigs made by blender/plants/kit.py and the vein pictures made by blender/plants/veins.py.
import * as THREE from 'three/webgpu';
import { pictures } from '../shared/pictures.js';
export const LAYERS = 7, VEIN = 512;
// playing: the same out of the small files (web.js)
export async function smallKit(web) { const [k, [veins]] = await Promise.all([web.kit(), pictures([{ name: 'plants/veins', wrap: THREE.ClampToEdgeWrapping, aniso: 4 }])]), byName = {}; k.sprigs.forEach((s, i) => { s.id = i; byName[s.name] = s; }); return { ...k, byName, veins }; }
export async function loadKit(base = '/plants/') {
  const [j, b, pic] = await Promise.all([fetch(base + 'kit.json').then(r => r.json()), fetch(base + 'kit.bin').then(r => r.arrayBuffer()), veins(base + 'veins.png')]);
  const at = (k, T) => new T(b, j.off[k][0], j.off[k][1]), g = { position: new THREE.BufferAttribute(at('pos', Int16Array), 4, true), pivot: new THREE.BufferAttribute(at('piv', Int16Array), 4, true), nrm: new THREE.BufferAttribute(at('nrm', Int8Array), 4, true), uv: new THREE.BufferAttribute(at('uv', Uint16Array), 2, true), part: new THREE.BufferAttribute(at('mat', Uint8Array), 4, true) };
  let ix = at('idx', Uint16Array); if (ix.length & 1) { const c = new Uint16Array(ix.length + 1); c.set(ix); ix = c; }
  const byName = {}; j.sprigs.forEach((s, i) => { s.id = i; byName[s.name] = s; });
  return { attributes: g, index: new THREE.BufferAttribute(ix, 1), sprigs: j.sprigs, byName, veins: pic };
}
async function veins(url) {   // layers stand on top of each other, colour channels left, the fourth channel right
  const bmp = await createImageBitmap(await (await fetch(url)).blob(), { colorSpaceConversion: 'none', premultiplyAlpha: 'none' }), c = new OffscreenCanvas(bmp.width, bmp.height), x = c.getContext('2d', { willReadFrequently: true, colorSpace: 'srgb' }); x.drawImage(bmp, 0, 0); bmp.close();
  const N = VEIN, d = new Uint8Array(N * N * 4 * LAYERS); for (let l = 0; l < LAYERS; l++) { const p = x.getImageData(0, l * N, N * 2, N).data, o = l * N * N * 4; for (let r = 0; r < N; r++) for (let i = 0; i < N; i++) { const a = o + ((N - 1 - r) * N + i) * 4, s = (r * N * 2 + i) * 4; d[a] = p[s]; d[a + 1] = p[s + 1]; d[a + 2] = p[s + 2]; d[a + 3] = p[s + N * 4]; } }
  const t = new THREE.DataArrayTexture(d, N, N, LAYERS); t.format = THREE.RGBAFormat; t.type = THREE.UnsignedByteType; t.colorSpace = THREE.NoColorSpace; t.wrapS = t.wrapT = THREE.ClampToEdgeWrapping; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.anisotropy = 4; t.generateMipmaps = true; t.needsUpdate = true; return t;
}
