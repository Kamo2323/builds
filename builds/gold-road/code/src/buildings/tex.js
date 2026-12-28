// Loads the building pictures: 16 surfaces (colour + height, normal + roughness + small shade), the dirt masks and the signs. Made by blender/buildings/textures.py and signs.py.
import * as THREE from 'three/webgpu'; import { loadArray } from '../concrete/tex.js'; import { read } from 'three/addons/libs/ktx-parse.module.js'; import { ZSTDDecoder } from 'three/addons/libs/zstddec.module.js'; import { L } from '../shared/level.js'; import { get } from '../shared/files.js'; import { pictures } from '../shared/pictures.js';
export async function loadFlat(url, { srgb = false, wrap = THREE.RepeatWrapping, aniso = 8 } = {}) {          // one BC7 picture of any shape
  const z = new ZSTDDecoder(); await z.init(); const k = read(new Uint8Array(await get(url, { rank: 2 }))), w = k.pixelWidth, h = k.pixelHeight, mips = k.levels.map((l, i) => ({ data: z.decode(l.levelData, l.uncompressedByteLength), width: Math.max(1, w >> i), height: Math.max(1, h >> i) }));
  const t = new THREE.CompressedTexture(mips, w, h, THREE.RGBA_BPTC_Format, THREE.UnsignedByteType); t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.wrapS = t.wrapT = wrap; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.anisotropy = aniso; t.needsUpdate = true; return t;
}
export async function loadBuildingTextures(base = '/buildings/tex/') {
  if (!L.film && base === '/buildings/tex/') { const [[A, B], [N], [S]] = await Promise.all([pictures([{ name: 'buildings/a', srgb: true }, { name: 'buildings/b' }]), pictures([{ name: 'buildings/n' }]), pictures([{ name: 'buildings/sign', srgb: true }])]); return { A, B, N, S, bytes: (32 * A.image.width ** 2 + N.image.width ** 2 + S.image.width ** 2 / 2) * 4 / 3, dispose() { for (const t of [A, B, N, S]) t.dispose(); } }; }
  const l = p => Array.from({ length: 16 }, (_, i) => `${base}${p}_${i}.ktx2`), [A, B, N, S] = await Promise.all([loadArray(l('a'), { srgb: true }), loadArray(l('b')), loadFlat(base + 'n_0.ktx2'), loadFlat(base + 'sign.ktx2', { srgb: true })]);
  return { A, B, N, S, bytes: 32 * 1024 * 1024 * 4 / 3 + (1 + 2) * 1024 * 1024 * 4 / 3, dispose() { for (const t of [A, B, N, S]) t.dispose(); } };
}
