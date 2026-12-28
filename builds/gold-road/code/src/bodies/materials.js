// Plain but honest materials for the two stand-in bodies: skin with a soft red edge between light and shade, wet eyes, grey cloth suit.
import * as THREE from 'three/webgpu'; import { setReactive } from '../shared/material.js';
import { texture, normalMap, uv, vec2, vec3, float, positionLocal, normalView, positionViewDirection, mx_noise_float, vertexColor, mix, saturate, dot, normalWorld, uniform } from 'three/tsl';
import { SUN_DIR } from '../shared/world.js';
const made = new Map();
function make(name, old, who) {
  const key = who + name; if (made.has(key)) return made.get(key); const map = old.map, N = old.normalMap; let m;
  if (map) map.anisotropy = 8;
  if (name === 'skin') { m = new THREE.MeshPhysicalNodeMaterial({ map, normalMap: N, roughness: .50, specularIntensity: .75, sheen: .25, sheenRoughness: .45, sheenColor: new THREE.Color('#ffb79a') }); N.anisotropy = 8; m.normalScale.set(.55, .55); }
  else if (name === 'eye') m = new THREE.MeshPhysicalNodeMaterial({ map, roughness: .3 });
  else if (name === 'cornea') { m = new THREE.MeshPhysicalNodeMaterial({ color: '#000000', roughness: .03, transparent: true, opacity: .0, depthWrite: false }); const f = float(1).sub(saturate(dot(normalView, positionViewDirection))); m.opacityNode = f.pow(4).mul(.5).add(.045); m.blending = THREE.NormalBlending; m.premultipliedAlpha = false; }
  else if (name === 'brow' || name === 'lash') m = new THREE.MeshStandardNodeMaterial({ map, transparent: true, alphaTest: .02, roughness: .6, side: THREE.DoubleSide, depthWrite: false });
  else if (name === 'teeth' || name === 'tongue') m = new THREE.MeshPhysicalNodeMaterial({ map, roughness: .3 });
  else if (name === 'hair') m = new THREE.MeshPhysicalNodeMaterial({ map, normalMap: N, roughness: .46, specularIntensity: .8, side: THREE.DoubleSide });
  else { m = new THREE.MeshPhysicalNodeMaterial({ vertexColors: true, roughness: .88, sheen: .35, sheenRoughness: .6, sheenColor: new THREE.Color('#aab0ba') }); }
  setReactive(m, name === 'hair' ? .2 : 0); m.name = name; made.set(key, m); return m;
}
export function dress(mesh, who) { for (const k in mesh) { const o = mesh[k]; o.material = make(o.material.name, o.material, who); } if (mesh.lashes) mesh.lashes.castShadow = false; if (mesh.brows) mesh.brows.castShadow = false; }
