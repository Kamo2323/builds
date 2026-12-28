// The painted sheets of the props: *_c.ktx2 holds colour and metal, *_n.ktx2 holds normal x y, roughness and shade (blender/props/brush.py).
import * as THREE from 'three/webgpu'; import { read } from 'three/addons/libs/ktx-parse.module.js'; import { ZSTDDecoder } from 'three/addons/libs/zstddec.module.js'; import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { Fn, uv, vec2, vec3, vec4, float, texture, positionView, positionWorld, normalView, userData, mix, smoothstep, sqrt, max, saturate, uniform, attribute } from 'three/tsl'; import { setReactive } from '../shared/material.js'; import { get } from '../shared/files.js';
let zstd; const ready = () => zstd ||= (async () => { const z = new ZSTDDecoder(); await z.init(); return z; })();
export async function loadSheet(url, srgb) {
  const z = await ready(), k = read(new Uint8Array(await get(url))), w = k.pixelWidth, h = k.pixelHeight;
  const t = new THREE.CompressedTexture(k.levels.map((l, i) => ({ data: z.decode(l.levelData, l.uncompressedByteLength), width: Math.max(1, w >> i), height: Math.max(1, h >> i) })), w, h, THREE.RGBA_BPTC_Format, THREE.UnsignedByteType);
  t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.anisotropy = 8; t.flipY = false; t.generateMipmaps = false; t.name = url.split('/').pop(); t.needsUpdate = true; t.onUpdate = () => { for (const m of t.mipmaps) m.data = null; t.onUpdate = null; }; return t;
}
// Bumps from the sheet without stored tangents. n: x along u, y against v (up in the picture)
export const bump = (nx, ny, nz) => Fn(() => {
  const N = normalView.toVar(), p1 = positionView.dFdx().toVar(), p2 = positionView.dFdy().toVar(), a = uv().dFdx().toVar(), b = uv().dFdy().toVar(), s = a.x.mul(b.y).sub(b.x.mul(a.y)).sign(), T = p1.mul(b.y).sub(p2.mul(a.y)).mul(s).toVar(), B = p2.mul(a.x).sub(p1.mul(b.x)).mul(s).toVar();
  T.subAssign(N.mul(N.dot(T))); B.subAssign(N.mul(N.dot(B))); const k = max(T.dot(T), 1e-20).inverseSqrt(), q = max(B.dot(B), 1e-20).inverseSqrt(); return T.mul(k.mul(nx)).sub(B.mul(q.mul(ny))).add(N.mul(nz)).normalize();
})();
// wet: 0 dry, 1 dripping. Reads mesh.userData.wet, or the instance number where many are drawn at once.
export function sheetMaterial(C, N, { wet = userData('wet', 'float'), tint = null, both = false, bumps = 1 } = {}) {
  const m = new THREE.MeshStandardNodeMaterial(), c = texture(C, uv()), n = texture(N, uv()), xy = n.xy.mul(2).sub(1).mul(bumps), film = saturate(wet).toVar(); if (both) m.side = THREE.DoubleSide;
  const metal = c.a, base = tint ? c.rgb.mul(tint) : c.rgb; m.colorNode = base.mul(mix(float(1), mix(float(.52), float(.86), metal), film)); m.metalnessNode = metal; m.roughnessNode = mix(n.b, n.b.mul(.28).add(.05), film); m.aoNode = n.a; m.normalNode = bump(xy.x, xy.y, sqrt(max(float(1).sub(xy.dot(xy)), .05))); return setReactive(m, .1);
}
export async function loadModels(url) {               // { mesh: { name: geometry }, at: { name: Matrix4 }, box: { name: Box3 } }
  const g = await new GLTFLoader().loadAsync(url), mesh = {}, at = {}; g.scene.updateMatrixWorld(true);
  g.scene.traverse(o => { if (o.isMesh) { const n = o.name; o.geometry.deleteAttribute('tangent'); o.geometry.computeBoundingBox(); o.geometry.computeBoundingSphere(); mesh[n] = o.geometry; o.geometry.name = n; if (o.morphTargetDictionary) o.geometry.userData.morphs = o.morphTargetDictionary; } else if (o !== g.scene) at[o.name] = o.matrixWorld.clone(); }); return { mesh, at };
}
