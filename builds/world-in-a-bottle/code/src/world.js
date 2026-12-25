// Shared pieces for the 3D models inside the bottle: textures, materials and the light rig.
// Every texture is a Nano Banana 3 image (assets/tex). Units are bottle units: the bottle's inner radius is 1.
import * as THREE from 'three';

export const LOOP = 12, TAU = Math.PI * 2, WL = -0.3;
export const rad = (d) => (d * Math.PI) / 180;
export const clamp = (x, a, b) => Math.min(b, Math.max(a, x));
export const smooth = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };

const TILES = ['hullwood', 'deckwood', 'sail', 'rock', 'grass', 'plaster', 'roof', 'stonewall', 'cobble', 'iron', 'rope', 'paintwood'];
const SHEETS = ['facades', 'stern'];

// T.<name> = { map, normalMap } for the seamless tiles, plus emissiveMap for the two window sheets, plus T.puffs and T.plants (2 by 2 sprite sheets with alpha) and T.sky.
export async function loadTextures(renderer) {
  const loader = new THREE.TextureLoader(), aniso = renderer.capabilities.getMaxAnisotropy();
  const load = (file, srgb, wrap) => new Promise((res, rej) => loader.load(`assets/tex/${file}`, (t) => {
    t.wrapS = t.wrapT = wrap; t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.anisotropy = aniso; res(t);
  }, undefined, rej));
  const T = {}, jobs = [];
  for (const n of TILES) { T[n] = {}; jobs.push(load(`${n}.jpg`, true, THREE.RepeatWrapping).then((t) => (T[n].map = t)), load(`${n}_n.jpg`, false, THREE.RepeatWrapping).then((t) => (T[n].normalMap = t))); }
  for (const n of SHEETS) { T[n] = {}; jobs.push(load(`${n}.jpg`, true, THREE.ClampToEdgeWrapping).then((t) => (T[n].map = t)), load(`${n}_n.jpg`, false, THREE.ClampToEdgeWrapping).then((t) => (T[n].normalMap = t)), load(`${n}_e.jpg`, true, THREE.ClampToEdgeWrapping).then((t) => (T[n].emissiveMap = t))); }
  jobs.push(load('puffs.png', true, THREE.ClampToEdgeWrapping).then((t) => (T.puffs = t)), load('plants.png', true, THREE.ClampToEdgeWrapping).then((t) => (T.plants = t)), load('sky.jpg', true, THREE.MirroredRepeatWrapping).then((t) => (T.sky = t)));
  await Promise.all(jobs);
  return T;
}

// A lit material from one of the texture sets. UVs are expected in tile units (1 uv = one repeat of the texture).
export function std(T, name, o = {}) {
  const s = T[name];
  const m = new THREE.MeshStandardMaterial({
    map: s.map, normalMap: s.normalMap, normalScale: new THREE.Vector2(o.bump ?? 1, o.bump ?? 1),
    color: new THREE.Color(o.color ?? 0xffffff), roughness: o.roughness ?? 0.8, metalness: o.metalness ?? 0,
    side: o.side ?? THREE.FrontSide, envMapIntensity: o.env ?? 1,
  });
  if (s.emissiveMap && o.glow !== 0) { m.emissiveMap = s.emissiveMap; m.emissive = new THREE.Color(o.glowColor ?? 0xffffff); m.emissiveIntensity = o.glow ?? 2.2; }
  return m;
}

// The storm's lights. Standard materials react to them, and three of them cast shadows.
export function makeRig(scene, renderer, T) {
  renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  const pm = new THREE.PMREMGenerator(renderer);
  const envTex = T.sky.clone(); envTex.mapping = THREE.EquirectangularReflectionMapping; envTex.needsUpdate = true;
  scene.environment = pm.fromEquirectangular(envTex).texture; scene.environmentIntensity = 0.9;

  const hemi = new THREE.HemisphereLight(0x7d95b8, 0x12414a, 1.5); scene.add(hemi);
  const shadowed = (l, size, half, near, far, bias) => {
    l.castShadow = true; l.shadow.mapSize.set(size, size); l.shadow.bias = bias; l.shadow.normalBias = 0.006; l.shadow.radius = 2.5;
    const c = l.shadow.camera; c.near = near; c.far = far; if (c.isOrthographicCamera) { c.left = -half; c.right = half; c.top = half; c.bottom = -half; } c.updateProjectionMatrix();
  };
  // cold storm light from high behind and to the left
  const moon = new THREE.DirectionalLight(0x9dbcf0, 3.2); moon.position.set(-2.2, 3.0, -1.6); moon.target.position.set(0, -0.2, 0); shadowed(moon, 4096, 2.6, 0.5, 9, -0.0006); scene.add(moon, moon.target);
  // a soft cool fill from the viewer's side so shadowed faces keep their detail
  const fill = new THREE.DirectionalLight(0x5f93a8, 1.1); fill.position.set(1.0, 0.8, 3.0); scene.add(fill);
  // the lighthouse: a warm glow around the lamp and a rotating beam
  const lamp = new THREE.PointLight(0xffb463, 0.55, 2.2, 2); scene.add(lamp);
  const beam = new THREE.SpotLight(0xffc47e, 9, 5, rad(11), 0.7, 1.6); shadowed(beam, 2048, 0, 0.05, 5, -0.0008); scene.add(beam, beam.target);
  // lightning
  const flash = new THREE.DirectionalLight(0xc4d6ff, 0); flash.target.position.set(0, -0.2, 0); shadowed(flash, 4096, 2.6, 0.2, 9, -0.0006); scene.add(flash, flash.target);

  return {
    hemi, moon, fill, lamp, beam, flash,
    // lampPos and beamDir are in world space. flash is 0..1, flashPos is where the bolt is.
    set({ lampPos, beamDir, flash: f = 0, flashPos, centre }) {
      if (lampPos) { lamp.position.copy(lampPos); beam.position.copy(lampPos); }
      if (beamDir) beam.target.position.copy(beam.position).addScaledVector(beamDir, 1);
      beam.target.updateMatrixWorld();
      flash.intensity = f * 7.0; hemi.intensity = 1.5 + f * 1.2;
      if (flashPos) { const c = centre ?? flash.target.position; flash.position.copy(flashPos).sub(c).normalize().multiplyScalar(4).add(c); flash.position.y = Math.max(flash.position.y, 1.6); }
      if (centre) { flash.target.position.copy(centre); moon.target.position.copy(centre); moon.position.set(centre.x - 2.2, centre.y + 3.2, centre.z - 1.6); }
      flash.target.updateMatrixWorld(); moon.target.updateMatrixWorld();
    },
  };
}
