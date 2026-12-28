// What the driver sees of the car. The driving itself is boxCar() of src/core. Dress: the free stand-in model of the paint part, else the plain blue car of the core's test page.
import * as THREE from 'three/webgpu'; import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'; import { rides } from '../shared/material.js';
const NAMES = ['WheelFrontL', 'WheelFrontR', 'WheelRearL', 'WheelRearR'];                                                   // the core counts its wheels in this order
export async function modelCar(url = '/paint/standin.glb') {
  const group = new THREE.Group(), model = (await new GLTFLoader().loadAsync(url)).scene; group.name = 'car'; group.add(model); group.updateMatrixWorld(true);
  const wheels = NAMES.map(n => model.getObjectByName(n)); if (wheels.some(w => !w)) throw new Error('car model without ' + NAMES[wheels.findIndex(w => !w)]);
  for (const w of wheels) group.attach(w); const mid = wheels.reduce((s, w) => s + w.position.z, 0) / 4; model.position.z -= mid; for (const w of wheels) w.position.z -= mid;      // the core turns about the middle between the axles
  if (wheels[0].position.z < 0) throw new Error('car model looks backwards'); if (wheels[0].position.x < 0) throw new Error('car model has left and right swapped');
  const axle = new THREE.Vector3(), rest = wheels.map(w => { axle.set(1, 0, 0).applyQuaternion(w.quaternion); w.quaternion.premultiply(new THREE.Quaternion().setFromUnitVectors(axle, new THREE.Vector3(1, 0, 0))); return { q: w.quaternion.clone(), y: w.position.y }; }), steer = new THREE.Quaternion(), turn = new THREE.Quaternion(), X = new THREE.Vector3(1, 0, 0), Y = new THREE.Vector3(0, 1, 0);                      // the model stands with its front wheels steered by 30 degrees, that is taken out
  model.traverse(o => { if (o.isMesh) o.castShadow = o.receiveShadow = true; }); for (const w of wheels) { w.traverse(o => { if (o.isMesh) o.castShadow = o.receiveShadow = true; }); rides(w, group); }
  return { group, wheels, name: 'model', update(v) { group.position.copy(v.thing.position); group.quaternion.copy(v.thing.quaternion); for (let i = 0; i < 4; i++) { const k = v.wheels[i], w = wheels[i]; w.position.y = rest[i].y + .25 - k.drop; w.quaternion.copy(steer.setFromAxisAngle(Y, k.steer)).multiply(turn.setFromAxisAngle(X, k.turn)).multiply(rest[i].q); } } };
}
