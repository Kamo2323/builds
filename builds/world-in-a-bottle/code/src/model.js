// Viewer for one model under the storm light rig: model.html?m=ship. Used by tools/turn.mjs.
import * as THREE from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { loadTextures, makeRig, rad, LOOP, TAU } from './world.js';

const W = 1920, H = 1080, q = new URLSearchParams(location.search), name = q.get('m') || 'ship';
try {
  const renderer = new THREE.WebGLRenderer({ antialias: false, preserveDrawingBuffer: true });
  renderer.setPixelRatio(1); renderer.setSize(W, H, false); renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.05;
  document.body.append(renderer.domElement);
  const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(40, W / H, 0.01, 100);
  const T = await loadTextures(renderer);
  const rig = makeRig(scene, renderer, T);
  const sky = new THREE.Mesh(new THREE.SphereGeometry(30, 48, 24), new THREE.MeshBasicMaterial({ map: T.sky, side: THREE.BackSide, color: 0x6a6a6a }));
  T.sky.repeat.set(2, 1); scene.add(sky);
  const sea = new THREE.Mesh(new THREE.PlaneGeometry(14, 14).rotateX(-Math.PI / 2), new THREE.MeshStandardMaterial({ color: 0x0c3a42, roughness: 0.22, metalness: 0 }));
  sea.receiveShadow = true; scene.add(sea);
  const mod = await import(`./${name}.js`);
  const obj = mod.build(T); scene.add(obj.group);
  const target = new THREE.WebGLRenderTarget(W, H, { type: THREE.HalfFloatType, samples: 4 });
  const composer = new EffectComposer(renderer, target);
  composer.addPass(new RenderPass(scene, camera)); composer.addPass(new UnrealBloomPass(new THREE.Vector2(W, H), 0.62, 0.7, 0.78)); composer.addPass(new OutputPass());
  // v: az and el in degrees, r distance, tx ty tz look-at point, t seconds, flash 0..1, beam degrees (default follows t), fov
  window.renderView = (v = {}) => {
    const t = v.t ?? 0; obj.update?.(t);
    const lampPos = obj.lampPos ? obj.group.localToWorld(obj.lampPos.clone()) : new THREE.Vector3(1.75, 0.85, -0.08);
    const a = v.beam !== undefined ? rad(v.beam) : rad(16) + (TAU * 3 * t) / LOOP;
    rig.set({ lampPos, beamDir: new THREE.Vector3(Math.cos(a), -0.12, Math.sin(a)).normalize(), flash: v.flash ?? 0, flashPos: new THREE.Vector3(-0.3, 1.0, -0.7), centre: new THREE.Vector3(0, 0.1, 0) });
    const az = rad(v.az ?? 30), el = rad(v.el ?? 10), r = v.r ?? 1.8, tg = new THREE.Vector3(v.tx ?? 0, v.ty ?? 0.25, v.tz ?? 0);
    camera.fov = v.fov ?? 40; camera.updateProjectionMatrix();
    camera.position.set(tg.x + r * Math.sin(az) * Math.cos(el), tg.y + r * Math.sin(el), tg.z + r * Math.cos(az) * Math.cos(el)); camera.lookAt(tg);
    composer.render();
  };
  window.__info = () => ({ calls: renderer.info.render.calls, tris: renderer.info.render.triangles });
  window.renderView(); window.__ready = true;
} catch (e) { console.error(e); window.__error = String(e && e.stack || e); }
