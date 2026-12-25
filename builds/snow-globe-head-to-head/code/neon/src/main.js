import * as THREE from 'three';
import { EffectComposer } from 'three/examples/jsm/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/examples/jsm/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/examples/jsm/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/examples/jsm/postprocessing/OutputPass.js';

import {
  FPS,
  TOTAL_FRAMES,
  GLOBE_RADIUS,
  GLOBE_REST_Y,
  clamp,
  smootherstep,
  getGlobeMotion,
} from './constants.js';
import { createStudyEnvironment } from './textures.js';
import { buildStudyDesk, buildGlobePedestal } from './desk.js';
import { buildMiniatureCity } from './city.js';
import { buildCityLife } from './life.js';
import { buildGlassDome, buildHandForce, buildSnowSystem } from './globe.js';
import { createCinematicFinishPass } from './postfx.js';

// =========================================================================
// TIME-PARAMETERIZED SMOOTH HERMITE / CATMULL-ROM CAMERA INTERPOLATOR
// Guarantees C1-continuous velvety camera motion AND frame-exact beat alignment!
// =========================================================================
const CAMERA_KEYS = [
  // 0:00.0 - 0:02.0: Wide on dark wooden desk -> FAST dramatic push toward the snow globe!
  { t:  0.00, pos: [-10.2, 11.2, 38.0], target: [ 0.0,  7.6,  0.0], fov: 38 },
  { t:  1.15, pos: [ -5.4,  9.8, 30.8], target: [ 0.0,  7.8,  0.0], fov: 39 },
  { t:  2.00, pos: [ -2.2,  9.8, 28.4], target: [ 0.1,  8.8,  0.0], fov: 40 }, // Exact Shake Start (2.0 s)!

  // 0:02.0 - 0:03.5: Hand-shaped force shakes the globe -> snow explodes upward -> charge into glass!
  { t:  2.65, pos: [ -1.2, 10.4, 30.6], target: [ 0.2,  9.2,  0.0], fov: 41 }, // Peak shake & bursting snow!
  { t:  3.15, pos: [  0.4,  8.2, 19.6], target: [ 0.7,  6.7,  1.8], fov: 43 },
  { t:  3.52, pos: [  1.45, 6.45, 9.82], target: [ 0.85, 5.85, 2.2], fov: 47 }, // EXACT GLASS ENTRY (3.5 s)!

  // 0:03.5 - 0:09.0: Low Entry Boulevard flight -> meeting Hero Vintage Tram (4 · ALTSTADT) & hanging shop signs!
  { t:  4.90, pos: [  1.68, 5.78, 6.45], target: [ 0.05, 5.55, 2.1], fov: 50 },
  { t:  6.80, pos: [  1.68, 5.76, 4.70], target: [-0.25, 5.65, 1.4], fov: 51 }, // Hero Vintage Tram right beside us!

  // 0:09.0 - 0:13.2: Extended city tour! Sweeping around South-West Tram Avenue & Festive Market Alley!
  { t:  9.10, pos: [  0.55, 5.78, 4.95], target: [-2.85, 6.10, 2.6], fov: 52 },
  { t: 11.40, pos: [ -1.15, 5.82, 4.65], target: [-2.25, 7.15, -0.5], fov: 53 }, // Cozy street framing Tram #2 & Clock Tower!
  { t: 13.40, pos: [  1.35, 5.92, 3.45], target: [-0.85, 7.25, -0.9], fov: 54 },

  // 0:13.4 - 0:17.2: HERO Lit Central Square, Clock Tower, Sparkling Festive Tree & Catenary Fairy Lights!
  { t: 15.00, pos: [  1.88, 6.02, 2.92], target: [-0.72, 7.62, -1.05], fov: 55 }, // Frame Grab Hero (0:15)!
  { t: 16.90, pos: [  2.65, 6.18, -0.35], target: [ 0.30, 6.05, -2.65], fov: 53 },

  // 0:17.2 - 0:24.0: Mirror-Reflective Frozen Canal, 14 Skaters w/ Ice Trails, Garlanded Arched Bridge & Gatehouse!
  { t: 18.40, pos: [  3.55, 6.02, -2.95], target: [ 0.35, 5.18, -4.55], fov: 52 },
  { t: 20.30, pos: [  1.35, 5.50, -4.32], target: [-1.85, 5.20, -4.55], fov: 53 },
  { t: 21.95, pos: [ -2.25, 5.48, -4.50], target: [-4.95, 5.42, -3.15], fov: 53 }, // Threading under West Bridge!
  { t: 23.30, pos: [ -4.65, 6.20, -2.95], target: [-1.85, 7.15, -0.80], fov: 51 },

  // 0:24.0 - 0:28.0: EXACT RISE ABOVE ROOFTOPS (24.0 s) -> Pull back out through glass -> Whole globe glows on desk!
  { t: 24.00, pos: [ -4.35, 9.15,  0.65], target: [-0.55, 7.25, -0.40], fov: 49 }, // Exact Rooftop Rise (24.0 s)!
  { t: 24.92, pos: [ -0.75, 11.45, 6.35], target: [ 0.00, 7.10, -0.35], fov: 47 },
  { t: 25.28, pos: [  0.45, 11.05, 9.55], target: [ 0.00, 7.45, -0.10], fov: 45 }, // Exact Glass Exit (25.3 s)!
  { t: 26.00, pos: [  2.65, 10.05, 29.80], target: [ 0.00, 7.65,  0.00], fov: 40 }, // Frame Grab Hero (0:26)!
  { t: 28.00, pos: [  4.85, 10.25, 33.80], target: [ 0.00, 7.60,  0.00], fov: 38 }, // Exact Fade Start (28.0 s)!

  // 0:28.0 - 0:30.0: Gentle serene drift while fading smoothly to pure black
  { t: 30.00, pos: [  5.55, 10.45, 35.80], target: [ 0.00, 7.60,  0.00], fov: 38 },
];

// Monotone-safe non-uniform Catmull-Rom / Hermite evaluator in time
function evalSplineScalar(keys, getVal, t) {
  const n = keys.length;
  if (t <= keys[0].t) return getVal(keys[0]);
  if (t >= keys[n - 1].t) return getVal(keys[n - 1]);

  let i = 0;
  while (i < n - 2 && t > keys[i + 1].t) i++;

  const k0 = keys[Math.max(0, i - 1)];
  const k1 = keys[i];
  const k2 = keys[i + 1];
  const k3 = keys[Math.min(n - 1, i + 2)];

  const dt = k2.t - k1.t;
  const u = (t - k1.t) / dt;

  const y0 = getVal(k0), y1 = getVal(k1), y2 = getVal(k2), y3 = getVal(k3);
  const s1 = (y2 - y1) / dt;

  // Compute time-normalized finite-difference tangents with overshoot clamp
  let m1 = i === 0 ? s1 : 0.5 * ((y1 - y0) / (k1.t - k0.t) + s1);
  let m2 = i === n - 2 ? s1 : 0.5 * (s1 + (y3 - y2) / (k3.t - k2.t));

  // Prevent cubic overshoot when segment slope reverses sharply (keeps camera clearance safe!)
  if (i > 0 && Math.sign(y1 - y0) !== Math.sign(y2 - y1)) m1 *= 0.35;
  if (i < n - 2 && Math.sign(y2 - y1) !== Math.sign(y3 - y2)) m2 *= 0.35;

  const u2 = u * u;
  const u3 = u2 * u;
  const h00 = 2 * u3 - 3 * u2 + 1;
  const h10 = u3 - 2 * u2 + u;
  const h01 = -2 * u3 + 3 * u2;
  const h11 = u3 - u2;

  return h00 * y1 + h10 * (m1 * dt) + h01 * y2 + h11 * (m2 * dt);
}

function evalCameraState(t) {
  const pos = new THREE.Vector3(
    evalSplineScalar(CAMERA_KEYS, k => k.pos[0], t),
    evalSplineScalar(CAMERA_KEYS, k => k.pos[1], t),
    evalSplineScalar(CAMERA_KEYS, k => k.pos[2], t)
  );
  const target = new THREE.Vector3(
    evalSplineScalar(CAMERA_KEYS, k => k.target[0], t),
    evalSplineScalar(CAMERA_KEYS, k => k.target[1], t),
    evalSplineScalar(CAMERA_KEYS, k => k.target[2], t)
  );
  const fov = evalSplineScalar(CAMERA_KEYS, k => k.fov, t);
  return { pos, target, fov };
}

// =========================================================================
// MAIN SCENE & RENDERER INITIALIZATION
// =========================================================================
const WIDTH = 1920;
const HEIGHT = 1080;

const renderer = new THREE.WebGLRenderer({
  antialias: true,
  powerPreference: 'high-performance',
  preserveDrawingBuffer: true,
});
renderer.setSize(WIDTH, HEIGHT, false);
renderer.setPixelRatio(1);
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 0.92;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.outputColorSpace = THREE.SRGBColorSpace;
document.body.appendChild(renderer.domElement);

const scene = new THREE.Scene();
scene.background = new THREE.Color('#02040a');
scene.fog = new THREE.FogExp2('#040814', 0.0072);

const camera = new THREE.PerspectiveCamera(38, WIDTH / HEIGHT, 0.08, 180);

// Rich Procedural Night-Study PMREM Environment
scene.environment = createStudyEnvironment(renderer);

// =========================================================================
// CINEMATIC THREE-POINT + STUDY LIGHTING RIG (Sharp Warm-vs-Cold Separation!)
// =========================================================================
// Subtle nocturnal ambient fill (deep cool midnight shadows, never flat grey!)
const hemiLight = new THREE.HemisphereLight('#325a9c', '#24120a', 0.42);
scene.add(hemiLight);

// 1. Warm Golden Banker's Desk Lamp Key Light (left-front-upper, casting shadows across desk & globe)
const deskLampLight = new THREE.SpotLight('#ffa542', 195, 78, Math.PI * 0.38, 0.65, 1.35);
deskLampLight.position.set(-22, 17, 11);
deskLampLight.target.position.set(1, 5, 0);
deskLampLight.castShadow = true;
deskLampLight.shadow.mapSize.set(2048, 2048);
deskLampLight.shadow.bias = -0.0004;
deskLampLight.shadow.camera.near = 6;
deskLampLight.shadow.camera.far = 65;
scene.add(deskLampLight, deskLampLight.target);

// 2. Cold Cobalt-Blue Moonlit Window Rim Light (upper-right-rear, carving crisp icy-blue moonlight on snow & roofs!)
const moonLight = new THREE.DirectionalLight('#5a98ff', 2.15);
moonLight.position.set(24, 28, -14);
moonLight.castShadow = true;
moonLight.shadow.mapSize.set(2048, 2048);
moonLight.shadow.camera.left = -16;
moonLight.shadow.camera.right = 16;
moonLight.shadow.camera.top = 18;
moonLight.shadow.camera.bottom = -14;
moonLight.shadow.camera.near = 8;
moonLight.shadow.camera.far = 70;
moonLight.shadow.bias = -0.0005;
scene.add(moonLight);

// 3. Soft front-right cool moonlit rim fill so brass plaque, watch & glass edges sparkle
const fillLight = new THREE.PointLight('#5b8be0', 18, 46, 1.4);
fillLight.position.set(18, 12, 24);
scene.add(fillLight);

// 4. Warm Desk Bounce Light radiating outward from the glowing snow globe onto the dark walnut desk!
const globeRadiantLight = new THREE.PointLight('#ffa43d', 20, 34, 1.45);
globeRadiantLight.position.set(0, GLOBE_REST_Y - 1.5, 4.0);
scene.add(globeRadiantLight);

// =========================================================================
// BUILD WORLD & SNOW GLOBE SUBSYSTEMS
// =========================================================================
const desk = buildStudyDesk(scene);

// Master Snow Globe Group (pedestal + miniature city + life + glass + hand + snow)
// Moves as one rigid physical object when lifted and shaken during 0:06-0:09!
const globeGroup = new THREE.Group();
globeGroup.position.set(0, GLOBE_REST_Y, 0);
scene.add(globeGroup);

buildGlobePedestal(globeGroup);
const city = buildMiniatureCity(globeGroup);
const life = buildCityLife(globeGroup, city.tramCurve, city.canalCurve);
const glassDome = buildGlassDome(globeGroup);
const handForce = buildHandForce(globeGroup);
const snowSystem = buildSnowSystem(globeGroup);

// =========================================================================
// POST-PROCESSING COMPOSER (HalfFloat + Hardware DepthTexture -> Bloom -> ACES -> DoF + MotionBlur + Grade)
// =========================================================================
const depthTexture = new THREE.DepthTexture(WIDTH, HEIGHT);
depthTexture.type = THREE.FloatType;

const renderTarget = new THREE.WebGLRenderTarget(WIDTH, HEIGHT, {
  type: THREE.HalfFloatType,
  samples: 0, // DepthTexture attaches cleanly without MSAA resolve restriction; crisp cinema DoF + AA!
  depthTexture,
});
const composer = new EffectComposer(renderer, renderTarget);
composer.setSize(WIDTH, HEIGHT);

// Full-Resolution Pre-Glass Refraction Target (powers REAL spherical glass refraction bending the city!)
const refractRT = new THREE.WebGLRenderTarget(WIDTH, HEIGHT, {
  type: THREE.HalfFloatType,
  minFilter: THREE.LinearFilter,
  magFilter: THREE.LinearFilter,
});
glassDome.setRefractionTexture(refractRT.texture, WIDTH, HEIGHT);

const renderPass = new RenderPass(scene, camera);
composer.addPass(renderPass);

const bloomPass = new UnrealBloomPass(
  new THREE.Vector2(WIDTH, HEIGHT),
  0.22,  // strength: crisp controlled halation on genuine lights ONLY (zero glowing snow haze!)
  0.38,  // radius
  1.15   // threshold: strictly bright emissive filaments/windows/bulbs!
);
composer.addPass(bloomPass);

const outputPass = new OutputPass();
composer.addPass(outputPass);

const finishPass = createCinematicFinishPass();
finishPass.uniforms.tDepth.value = depthTexture;
composer.addPass(finishPass);

// =========================================================================
// DETERMINISTIC FRAME RENDERER (Called by Playwright offline capture loop!)
// =========================================================================
const tmpGlobeCenter = new THREE.Vector3();
const tmpViewProj = new THREE.Matrix4();
const tmpInvViewProj = new THREE.Matrix4();
const prevViewProj = new THREE.Matrix4();

function applyCameraPose(t, gm, outCam) {
  const camState = evalCameraState(t);
  const approxDist = camState.pos.distanceTo(gm.pos);
  const deskFactor = smootherstep(10.8, 16.0, approxDist);

  // Subtle organic handheld breathing drift strictly on the desk shots (0:00-0:09 & 0:25.5-0:30)!
  if (deskFactor > 0.001) {
    const hAmp = deskFactor * 0.16;
    camState.pos.x += (Math.sin(t * 0.72) * 0.7 + Math.sin(t * 1.63 + 1.1) * 0.3) * hAmp;
    camState.pos.y += (Math.cos(t * 0.58 + 0.5) * 0.7 + Math.sin(t * 1.41) * 0.3) * hAmp * 0.72;
    camState.target.x += Math.sin(t * 0.48 + 2.0) * hAmp * 0.25;
  }

  // Empathetic subtle micro-rumble during the vigorous hand shake (6.0-9.0 s)
  if (gm.shakeEnv > 0.01) {
    const rum = gm.shakeEnv * 0.14;
    camState.pos.x += Math.sin(t * 27.0) * rum;
    camState.pos.y += Math.cos(t * 31.0) * rum * 0.7;
  }

  outCam.position.copy(camState.pos);
  outCam.fov = camState.fov;
  const distToGlobe = outCam.position.distanceTo(gm.pos);
  const insideFactor = 1.0 - smootherstep(8.8, 10.6, distToGlobe);
  outCam.near = THREE.MathUtils.lerp(0.16, 0.05, insideFactor);
  outCam.updateProjectionMatrix();
  outCam.lookAt(camState.target);
  // Subtle organic handheld roll breath on desk shots
  if (deskFactor > 0.001) {
    outCam.rotateZ(Math.sin(t * 0.52 + 0.8) * 0.0038 * deskFactor);
  }
  outCam.updateMatrixWorld(true);
  // CRITICAL: Explicitly update matrixWorldInverse so prevViewProj & invViewProj are 100% exact!
  outCam.matrixWorldInverse.copy(outCam.matrixWorld).invert();
  return { camState, distToGlobe, insideFactor };
}

const prevCamHelper = new THREE.PerspectiveCamera(38, WIDTH / HEIGHT, 0.08, 180);

function renderFrame(frameIdx) {
  const f = clamp(Math.floor(frameIdx), 0, TOTAL_FRAMES - 1);
  const t = f / FPS;

  // 1. Evaluate Globe Shake Motion (6.00 s -> 8.95 s)
  const gm = getGlobeMotion(t);
  globeGroup.position.copy(gm.pos);
  globeGroup.rotation.copy(gm.rot);
  globeGroup.updateMatrixWorld(true);

  const finaleBoost = smootherstep(24.2, 27.2, t);

  // 2. Evaluate Current & Previous Frame Camera Pose (deterministic even when seeking arbitrarily!)
  const { distToGlobe: camDistToGlobe, insideFactor } = applyCameraPose(t, gm, camera);
  const tPrev = Math.max(0, (f - 1) / FPS);
  const gmPrev = getGlobeMotion(tPrev);
  applyCameraPose(tPrev, gmPrev, prevCamHelper);

  tmpViewProj.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse);
  tmpInvViewProj.copy(tmpViewProj).invert();
  prevViewProj.multiplyMatrices(prevCamHelper.projectionMatrix, prevCamHelper.matrixWorldInverse);

  globeRadiantLight.position.set(gm.pos.x, gm.pos.y + 0.6, gm.pos.z + 1.6);
  globeRadiantLight.intensity = (14 + finaleBoost * 10 + gm.shakeEnergy * 5) * (1.0 - insideFactor);

  // Adaptive subtle atmosphere fog (clean deep midnight clarity outside & subtle cozy depth inside)
  scene.fog.density = THREE.MathUtils.lerp(0.0062, 0.0135, insideFactor);

  // 3. Update All Animated Subsystems Deterministically
  desk.update(t, gm);
  city.update(t, insideFactor);
  life.update(t);
  const gripStrength = handForce.update(t, gm);
  glassDome.update(t, camDistToGlobe, gripStrength);
  snowSystem.update(f, t, insideFactor);

  // 4. PRE-GLASS REFRACTION SNAPSHOT PASS (when viewing curved glass globe from outside!)
  // Captures the crisp interior miniature city + desk behind the dome so glassMat bends the city via real Snell refraction!
  if (glassDome.outerGlass.visible) {
    glassDome.outerGlass.visible = false;
    renderer.setRenderTarget(refractRT);
    renderer.render(scene, camera);
    renderer.setRenderTarget(null);
    glassDome.outerGlass.visible = true;
    glassDome.glassUniforms.uHasRefract.value = 1.0;
  } else {
    glassDome.glassUniforms.uHasRefract.value = 0.0;
  }

  // 5. Update Cinema Post-Processing Uniforms (DoF + Velocity Motion Blur + Glass Cross + Grade + Fade)
  const distFromGlass = Math.abs(camDistToGlobe - GLOBE_RADIUS);
  const glassCross = Math.exp(-Math.pow(distFromGlass / 0.82, 2.0)) * (t > 3.1 && t < 26.2 ? 1.0 : 0.0);

  let fade = 1.0;
  if (t >= 28.0) {
    const fu = clamp((t - 28.0) / 1.92, 0.0, 1.0);
    fade = 0.5 * (1.0 + Math.cos(fu * Math.PI));
  }

  // Dynamic Depth-of-Field focus tracking:
  // Outside on desk -> focus sharply on the front hemisphere & brass plaque (camDistToGlobe - 7.5)
  // so frame 0, 1.5, 2.7, 26, 28 s keep the globe, snow & plaque 100% diamond-sharp while foreground books & far wall bokeh softly!
  // Inside city streets -> focus smoothly at ~4.8 units (hero tram / clock tower / skaters!)
  const focusDist = THREE.MathUtils.lerp(Math.max(4.0, camDistToGlobe - 7.5), 4.8, insideFactor);
  // Subtle controlled cinema bokeh aperture (crisp focal subject, creamy near foreground & distant backdrop!)
  const aperture = THREE.MathUtils.lerp(11.5, 3.6, insideFactor);

  // Silky 180-degree cinema shutter motion blur (disabled on frame 0; restrained & authentic during fast motion!)
  const motionBlurAmt = f === 0 ? 0.0 : THREE.MathUtils.lerp(0.22, 0.28, insideFactor);

  finishPass.uniforms.uTime.value = t;
  finishPass.uniforms.uGlassCross.value = glassCross;
  finishPass.uniforms.uFade.value = fade;
  finishPass.uniforms.uCameraNear.value = camera.near;
  finishPass.uniforms.uCameraFar.value = camera.far;
  finishPass.uniforms.uFocusDist.value = focusDist;
  finishPass.uniforms.uAperture.value = aperture;
  finishPass.uniforms.uInvViewProj.value.copy(tmpInvViewProj);
  finishPass.uniforms.uPrevViewProj.value.copy(prevViewProj);
  finishPass.uniforms.uMotionBlur.value = motionBlurAmt;

  // Subtle bloom lift during finale glow & shake magic (kept restrained for crisp night contrast!)
  bloomPass.strength = 0.21 + finaleBoost * 0.11 + gm.shakeEnergy * 0.04;

  // Ensure RenderPass ALWAYS writes into renderTarget1 so depthTexture is 100% exact same-frame on every frame (0..899)!
  composer.readBuffer = composer.renderTarget1;
  composer.writeBuffer = composer.renderTarget2;
  composer.render();

  return {
    frame: f,
    t: Number(t.toFixed(3)),
    camDistToGlobe: Number(camDistToGlobe.toFixed(2)),
    insideFactor: Number(insideFactor.toFixed(2)),
    fade: Number(fade.toFixed(3)),
  };
}

// Expose API for headless Playwright frame capture
window.renderFrame = renderFrame;
window.__READY__ = true;

// Render frame 0 immediately on load
renderFrame(0);
