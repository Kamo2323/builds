// The concrete pictures. Playing: src/shared/pictures.js, small levels first, sharper ones later. Film: the whole KTX2 files (BC7 or RGBA8 with zstd, one picture per file) in texture arrays, here.
import * as THREE from 'three/webgpu'; import { read } from 'three/addons/libs/ktx-parse.module.js'; import { ZSTDDecoder } from 'three/addons/libs/zstddec.module.js'; import { L } from '../shared/level.js'; import { get } from '../shared/files.js'; import { pictures } from '../shared/pictures.js';
let zstd; const ready = async () => { if (!zstd) { const z = new ZSTDDecoder(); zstd = z.init().then(() => z); } return zstd; };
export async function loadArray(urls, { srgb = false, aniso = 8 } = {}) {
  const z = await ready(), files = await Promise.all(urls.map(async u => { return read(new Uint8Array(await get(u, { rank: 2 }))); }));
  const k = files[0], w = k.pixelWidth, n = files.length, raw = k.vkFormat === 37, mips = k.levels.map((l, i) => { const size = l.uncompressedByteLength, data = new Uint8Array(size * n); files.forEach((f, j) => { if (f.pixelWidth !== w) throw new Error('size of ' + urls[j]); data.set(z.decode(f.levels[i].levelData, size), j * size); }); const s = Math.max(1, w >> i); return { data, width: s, height: s, depth: n }; });
  let t;                                                                   // r188 uploads ready mips of an array only for compressed pictures, so a raw one stays a single picture
  if (raw) { t = new THREE.DataTexture(mips[0].data, w, w); t.mipmaps = mips; } else t = new THREE.CompressedArrayTexture(mips, w, w, n, THREE.RGBA_BPTC_Format, THREE.UnsignedByteType);
  t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.anisotropy = aniso; t.generateMipmaps = false; t.needsUpdate = true; return t;
}
export const LAYER = { cast: 0, board: 1, boardOld: 2, aggregate: 3, broken: 4, moss: 5, asphalt: 6, asphaltOld: 7, grit: 8, rust: 9 };
export const DECAL = { curtain: 0, foot: 4, drain: 7, thin: 8, soft: 9, wide: 10, rust: 11, lime: 12, crack: 13, branch: 14, net: 15, hair: 16, mossy: 17, oil: 18, tyres: 19, branch2: 20, branch3: 21, board: 22, tags: 24, letters: 25 };
export async function loadConcreteTextures(base = '/concrete/tex/') {
  if (!L.film && base === '/concrete/tex/') { const [[A, B], [D], [N]] = await Promise.all([pictures([{ name: 'concrete/a', srgb: true }, { name: 'concrete/b' }]), pictures([{ name: 'concrete/d', srgb: true }]), pictures([{ name: 'concrete/n', aniso: 1 }])]); return { A, B, D, N, bytes: (20 * A.image.width ** 2 + 26 * D.image.width ** 2 + 4 * 512 * 512) * 4 / 3, dispose() { for (const t of [A, B, D, N]) t.dispose(); } }; }
  const l = (p, n) => Array.from({ length: n }, (_, i) => `${base}${p}_${i}.ktx2`), [A, B, D, N] = await Promise.all([loadArray(l('a', 10), { srgb: true }), loadArray(l('b', 10)), loadArray(l('d', 26), { srgb: true }), loadArray(l('n', 1), { aniso: 1 })]);
  return { A, B, D, N, bytes: (10 + 10) * 2048 * 2048 * 4 / 3 + 26 * 1024 * 1024 * 4 / 3 + 512 * 512 * 16 / 3, dispose() { for (const t of [A, B, D, N]) t.dispose(); } };
}
