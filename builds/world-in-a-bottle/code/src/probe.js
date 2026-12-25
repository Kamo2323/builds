import * as THREE from 'three';
import { std } from './world.js';
export function build(T) {
  const group = new THREE.Group();
  const add = (g, m, x, y, z) => { const o = new THREE.Mesh(g, m); o.position.set(x, y, z); o.castShadow = o.receiveShadow = true; group.add(o); return o; };
  const uvScale = (g, s) => { const a = g.attributes.uv; for (let i = 0; i < a.count; i++) a.setXY(i, a.getX(i) * s[0], a.getY(i) * s[1]); return g; };
  add(uvScale(new THREE.CylinderGeometry(0.07, 0.1, 0.7, 48), [3, 5]), std(T, 'plaster'), 0.5, 0.35, 0);
  add(uvScale(new THREE.BoxGeometry(0.6, 0.16, 0.2), [4, 1.2]), std(T, 'hullwood', { roughness: 0.6 }), -0.4, 0.08, 0);
  add(uvScale(new THREE.PlaneGeometry(0.4, 0.4, 8, 8), [1.5, 1.5]), std(T, 'sail', { side: THREE.DoubleSide, roughness: 0.9 }), -0.4, 0.45, 0).rotation.y = Math.PI / 2;
  add(uvScale(new THREE.IcosahedronGeometry(0.25, 4), [3, 2]), std(T, 'rock', { roughness: 0.55 }), 0.4, 0.02, 0.35);
  add(uvScale(new THREE.BoxGeometry(0.2, 0.2, 0.2), [1, 1]), std(T, 'facades'), 0.0, 0.1, 0.3);
  add(uvScale(new THREE.BoxGeometry(0.25, 0.02, 0.25), [2, 2]), std(T, 'roof'), 0.0, 0.21, 0.3);
  return { group, update() {} };
}
