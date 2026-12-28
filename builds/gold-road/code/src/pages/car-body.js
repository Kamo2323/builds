// ?page=car-body   the painted body on the test street, with the hard parts.  &level=0|1|2|film  &speed=15  &bare (body alone)  docs/car-body.md
//   import { loadBody } from './pages/car-body.js';  const body = await loadBody('film');  car.add(body);  await P.dress(car); body.userData.dressed();
import * as THREE from 'three/webgpu'; import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'; import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
/** The finished body in car axes (+z ahead, y = 0 on the road, origin between the axles). Material names follow docs/paint.md, paint dresses it.
 *  level 0 close, 1 driving, 2 far, 'film' the smoothest one (764,000 triangles). The film body is too large for the rays, so it brings level 0 along for them:
 *  after P.dress(car) call body.userData.dressed(), it hides that copy. */
export async function loadBody(level = 0) {
  const one = async (l, f) => { const g = (await loader.loadAsync(`car/body/body-${l}.glb`)).scene; g.traverse(o => { if (o.isMesh) { o.castShadow = o.receiveShadow = true; f?.(o); } }); return g; };
  if (level !== 'film') { const g = await one(level); g.name = 'Riptide body'; g.userData.dressed = () => {}; return g; }
  const g = new THREE.Group(), copy = await one(0); g.name = 'Riptide body'; g.add(await one('film', o => { o.userData.noRays = true; }), copy); g.userData.dressed = () => copy.traverse(o => { o.visible = false; }); return g;
}
/** Parts of the hard parts file which the body brings itself: arch shells, floor and the bay walls that would cut through the bonnet. */
export function tidy(parts) { const gone = []; parts.traverse(o => { if (/^(liner_|floor)/.test(o.name)) gone.push(o); }); for (const o of gone) o.removeFromParent(); return parts; }

if (new URLSearchParams(location.search).get('page') === 'car-body') {
  const [{ makeCtx }, { create: light }, { create: paint }, { street }] = await Promise.all([import('../shared/ctx.js'), import('../light/index.js'), import('../paint/index.js'), import('../paint/street.js')]);
  const ctx = await makeCtx(), q = ctx.query, L = await ctx.add(light), P = await ctx.add(paint, { light: L }); const S = await ctx.add(c => street(c, P, { dense: +(q.get('dense') || 1) }));
  const car = new THREE.Group(); car.name = 'car'; const body = await loadBody(q.get('level') || 0); car.add(body); if (!q.has('bare')) car.add(tidy((await loader.loadAsync('car/parts/parts-1.glb')).scene)); ctx.scene.add(car);
  const D = { x: 120, z: +(q.get('z') || 0), speed: +(q.get('speed') || 0), cam: null }, put = () => { car.position.set(D.x, 0, D.z); car.rotation.y = Math.PI / 2; car.updateMatrixWorld(true); }; put(); await P.dress(car); body.userData.dressed(); if (P.u?.dust) P.u.dust.value = 0;
  const v = new THREE.Vector3(), aim = () => { const [x, y, z, a, b, c, f] = D.cam; ctx.camera.position.copy(v.set(x, y, z).applyMatrix4(car.matrixWorld)); ctx.camera.fov = f; ctx.camera.updateProjectionMatrix(); ctx.camera.lookAt(v.set(a, b, c).applyMatrix4(car.matrixWorld)); ctx.camera.updateMatrixWorld(); };
  ctx.look = (x, y, z, a, b, c, f = 45) => { D.cam = [x, y, z, a, b, c, f]; aim(); };
  await ctx.add(() => ({ name: 'drive', update(dt) { D.x += D.speed * dt; if (D.x > S.length - 200) { D.x -= S.length - 360; ctx.view.cut(); } put(); if (D.cam) aim(); } })); const order = Object.keys(ctx.parts); ctx.parts = Object.fromEntries([...order.filter(k => k === 'drive'), ...order.filter(k => k !== 'drive')].map(k => [k, ctx.parts[k]]));
  ctx.look(-3.4, 1.0, 4.2, 0, .6, .4, 42); await ctx.start(); Object.assign(window.G, { paint: P, light: L, car, D, THREE, drive: s => { D.speed = s; } });
}
