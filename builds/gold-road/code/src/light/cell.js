// A baked piece of the world: public/light/<name>.glb plus its light pictures, all made by blender/light/cell.mjs.
//   const cell = await loadCell(ctx, '/light/corner', { material: (name, source) => myNodeMaterial })      every material gets the baked light of its cell
//   cell.bake(material)                         the same for a material made later. Placed copies bring an attribute lmRect (offset x, offset y, scale, layer) instead of userData.light
import * as THREE from 'three/webgpu'; import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'; import { Fn, uv, vec3, texture, userData, attribute, normalWorld, normalWorldGeometry, dot, max, uniform } from 'three/tsl'; import { loadKTX } from './ktx.js';
export const bakedNode = (light, dir, K, gain, copies = false) => Fn(() => {
  const r = copies ? attribute('lmRect', 'vec4') : userData('light', 'vec4'), at = uv(1).mul(r.z).add(r.xy), E = texture(light, at).depth(r.w.toInt()).rgb, s = texture(dir, at).depth(r.w.toInt()).rgb.mul(2).sub(1).toVar(), k = s.mul(s.abs()).mul(K);
  return E.mul(max(dot(k, normalWorld.sub(normalWorldGeometry)).add(1), .1)).mul(gain);
})();
export async function loadCell(ctx, url, { material, shadow = true, gain = uniform(1) } = {}) {
  const [info, light, dir, gltf] = await Promise.all([fetch(url + '.json').then(r => r.json()), loadKTX(url + '-light.ktx2'), loadKTX(url + '-dir.ktx2'), new GLTFLoader().loadAsync(url + '.glb')]), made = new Map(), cell = { info, light, dir, gain, group: gltf.scene, meshes: {}, materials: {} };
  light.anisotropy = 4; cell.node = bakedNode(light, dir, info.K, gain); cell.bake = (m, copies) => { m.lightMapNode = copies ? bakedNode(light, dir, info.K, gain, true) : cell.node; return m; };
  gltf.scene.traverse(o => {
    if (!o.isMesh) return; const s = o.material, own = !!o.userData.light; if (own) o.userData.light = new THREE.Vector4(...o.userData.light); const key = s.name + (own ? '' : ' free'); let m = made.get(key);
    if (!m) { m = material?.(s.name, s, own) || new THREE.MeshStandardNodeMaterial({ color: s.color, roughness: s.roughness, metalness: s.metalness }); m.name = key; if (own) cell.bake(m); made.set(key, m); cell.materials[key] = m; }
    o.material = m; o.castShadow = o.receiveShadow = shadow; cell.meshes[o.name] = o; o.matrixAutoUpdate = false; o.updateMatrix();
  });
  cell.dispose = () => { light.dispose(); dir.dispose(); made.forEach(m => m.dispose()); gltf.scene.traverse(o => o.geometry?.dispose()); }; return cell;
}
