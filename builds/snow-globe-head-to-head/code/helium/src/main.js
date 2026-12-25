import * as THREE from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { BokehPass } from 'three/addons/postprocessing/BokehPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';

import {
  GLOBE_CENTER_Y,
  createDeskAndStudy,
  createSnowGlobePedestalAndGlass,
  createHandForce,
} from './world.js';
import { createMiniatureCity } from './city.js';
import { DURATION, sampleCamera, getShakeEnvelope, auditCameraClearances } from './camera.js';

const W = 1920;
const H = 1080;

const renderer = new THREE.WebGLRenderer({
  antialias: true,
  powerPreference: 'high-performance',
  preserveDrawingBuffer: true,
});
renderer.setSize(W, H);
renderer.setPixelRatio(1);
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 0.94;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.outputColorSpace = THREE.SRGBColorSpace;
document.body.appendChild(renderer.domElement);

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x050912);
scene.fog = new THREE.FogExp2(0x091224, 0.014);

// Subtle procedural studio IBL environment so brass, glass & ice catch rich specular reflections!
const pmrem = new THREE.PMREMGenerator(renderer);
const envRT = pmrem.fromScene(new RoomEnvironment(), 0.04);
scene.environment = envRT.texture;
scene.environmentIntensity = 0.28;

const camera = new THREE.PerspectiveCamera(38, W / H, 0.04, 180);

// --- Dual-Key Cinematic Lighting (Warm Banker's Lamp Left vs Cool Moonlight Right) ---
const hemi = new THREE.HemisphereLight(0x3f65a6, 0x1c120c, 0.44);
scene.add(hemi);

const moonDir = new THREE.DirectionalLight(0x7aa8f0, 0.98);
moonDir.position.set(18, 22, -8);
moonDir.castShadow = true;
moonDir.shadow.mapSize.set(2048, 2048);
moonDir.shadow.camera.near = 2;
moonDir.shadow.camera.far = 60;
const sExt = 18;
moonDir.shadow.camera.left = -sExt;
moonDir.shadow.camera.right = sExt;
moonDir.shadow.camera.top = sExt;
moonDir.shadow.camera.bottom = -sExt;
moonDir.shadow.bias = -0.0005;
scene.add(moonDir);

// Subtle cool front rim bounce so dark walnut & miniature roofs keep gentle sculpted detail
const rimFill = new THREE.DirectionalLight(0x5a82c4, 0.42);
rimFill.position.set(-10, 8, 24);
scene.add(rimFill);

// Build worlds!
const desk = createDeskAndStudy(scene);
const globe = createSnowGlobePedestalAndGlass(scene);
const city = createMiniatureCity(globe.globeContent);
const hand = createHandForce(scene);

// Post-Processing Composer: Subtle Real Optical Depth of Field + Selective HDR Bloom + Glass Portal Optics + Film Grade + Fade to Black!
const composer = new EffectComposer(renderer);
const renderPass = new RenderPass(scene, camera);
composer.addPass(renderPass);

// Subtle cinema 35mm Depth of Field focusing sharply on the hero subject every frame!
const bokehPass = new BokehPass(scene, camera, {
  focus: 28.0,
  aperture: 0.00018,
  maxblur: 0.0038,
});
composer.addPass(bokehPass);

const bloomPass = new UnrealBloomPass(new THREE.Vector2(W, H), 0.24, 0.42, 1.12);
composer.addPass(bloomPass);

const cineShader = {
  uniforms: {
    tDiffuse: { value: null },
    uTime: { value: 0 },
    uCrossing: { value: 0 },
    uFade: { value: 1.0 },
    uInsideMix: { value: 0.0 },
    uGlobeCenterUV: { value: new THREE.Vector2(0.5, 0.5) },
    uGlobeRadiusUV: { value: 0.35 },
    uMotionBlur: { value: 0.0 },
    uBlurDir: { value: new THREE.Vector2(1.0, 0.0) },
  },
  vertexShader: `
    varying vec2 vUv;
    void main() {
      vUv = uv;
      gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
    }
  `,
  fragmentShader: `
    uniform sampler2D tDiffuse;
    uniform float uTime;
    uniform float uCrossing;
    uniform float uFade;
    uniform float uInsideMix;
    uniform vec2 uGlobeCenterUV;
    uniform float uGlobeRadiusUV;
    uniform float uMotionBlur;
    uniform vec2 uBlurDir;
    varying vec2 vUv;

    float hash(vec2 p) {
      return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453123);
    }

    vec3 sampleWarped(vec2 uv) {
      // Subtle optical thick-crystal dome refraction strictly inside the projected glass rim (zero edge pinch!)
      vec2 aspect = vec2(16.0 / 9.0, 1.0);
      vec2 delta = (uv - uGlobeCenterUV) * aspect;
      float r = length(delta) / max(uGlobeRadiusUV, 0.05);
      // Smooth bell fade goes cleanly to ZERO before r = 0.98 so glass silhouette stays a perfect circle!
      float inside = (1.0 - uInsideMix) * smoothstep(0.96, 0.72, r) * smoothstep(0.0, 0.25, uGlobeRadiusUV);
      float bend = inside * (0.011 * r * r);
      vec2 dirUV = normalize(delta + 1e-5) / aspect;
      vec2 wUv = uv - dirUV * bend;
      float disp = inside * pow(clamp(r, 0.0, 0.95), 3.0) * 0.0010;
      return vec3(
        texture2D(tDiffuse, wUv + dirUV * disp).r,
        texture2D(tDiffuse, wUv).g,
        texture2D(tDiffuse, wUv - dirUV * disp).b
      );
    }

    void main() {
      vec2 centered = vUv - 0.5;
      float r = length(centered);

      // Subtle optical refraction ripple right when piercing the glass shell!
      float ripple = sin(r * 26.0 - uTime * 18.0) * uCrossing * 0.0045 * smoothstep(0.05, 0.55, r);
      vec2 dir = normalize(centered + 1e-5);
      vec2 baseUv = vUv + dir * ripple;

      // Subtle 5-tap velocity/radial cinema motion blur during shake, glass dive, and pullout!
      vec3 col = sampleWarped(baseUv);
      if (uMotionBlur > 0.0005) {
        vec2 stepV = uBlurDir * uMotionBlur;
        col = col * 0.38
            + sampleWarped(baseUv + stepV) * 0.18
            + sampleWarped(baseUv - stepV) * 0.18
            + sampleWarped(baseUv + stepV * 2.0) * 0.13
            + sampleWarped(baseUv - stepV * 2.0) * 0.13;
      }

      // Crossing chromatic edge halo
      if (uCrossing > 0.01) {
        col.r = mix(col.r, sampleWarped(baseUv + dir * uCrossing * 0.008 * r).r, 0.65);
        col.b = mix(col.b, sampleWarped(baseUv - dir * uCrossing * 0.008 * r).b, 0.65);
      }

      // Soft luminous frosted caustic halo at glass crossing moment!
      float causticRim = pow(smoothstep(0.15, 0.72, r), 1.6) * uCrossing;
      col += mix(vec3(0.55, 0.85, 1.0), vec3(1.0, 0.88, 0.62), 0.35) * causticRim * 0.36;

      // Rich cinema contrast S-curve + deep velvety midnight blacks + clear warm-gold / cold-indigo split!
      col = pow(max(col, 0.0), vec3(1.04));
      float lum = dot(col, vec3(0.299, 0.587, 0.114));
      col = mix(col, col * col * (3.0 - 2.0 * clamp(col, 0.0, 1.0)), 0.18);
      col += vec3(-0.010, -0.002, 0.022) * (1.0 - smoothstep(0.0, 0.42, lum));
      col += vec3(0.020, 0.008, -0.012) * smoothstep(0.42, 0.92, lum);

      // Gentle framing vignette keeping shadows rich on mobile & desktop
      float vig = 1.0 - smoothstep(0.40, 0.90, r * (mix(1.16, 1.02, uInsideMix)));
      col *= mix(0.62, 1.0, vig);

      // Subtle fine film grain
      float grain = (hash(vUv * vec2(1920.0, 1080.0) + fract(uTime * 17.3)) - 0.5) * 0.009;
      col += grain;

      // Master fade to black at end (0:28 -> 0:30)
      col *= uFade;
      gl_FragColor = vec4(max(col, 0.0), 1.0);
    }
  `,
};
const cinePass = new ShaderPass(cineShader);
composer.addPass(cinePass);

const outputPass = new OutputPass();
composer.addPass(outputPass);

// Deterministic frame update function!
function updateScene(t) {
  const cam = sampleCamera(t);
  camera.position.copy(cam.pos);
  camera.fov = cam.fov;
  camera.updateProjectionMatrix();
  camera.lookAt(cam.look);
  camera.rotateZ(cam.roll);

  // Subtle fog ramp inside globe for deep miniature atmospheric perspective!
  scene.fog.density = THREE.MathUtils.lerp(0.012, 0.036, cam.insideMix);
  scene.fog.color.setHex(0x060c18).lerp(new THREE.Color(0x091428), cam.insideMix);

  // Animate desk props (candle flicker, window snow, dust motes)
  desk.flameMat.uniforms.uTime.value = t;
  desk.winGlowMat.uniforms.uTime.value = t;
  desk.moteMat.uniforms.uTime.value = t;
  desk.moteMat.uniforms.uOpacity.value = 1.0 - cam.insideMix;
  desk.moonShaftMat.uniforms.uOpacity.value = 1.0 - cam.insideMix;

  const sh = getShakeEnvelope(t);
  desk.flameMat.uniforms.uDraft.value = sh.handAlpha * 0.85 + Math.abs(sh.rotZ) * 3.0;
  desk.candleLight.intensity = 24 + Math.sin(t * 9.5) * 2.4 + Math.sin(t * 21.0) * 1.1;
  desk.candleGlow.material.opacity = 0.72 + Math.sin(t * 11.0) * 0.07;

  // Apply physical shake pivot to globe + pedestal + city + snow as one unified body!
  globe.globePivot.position.set(sh.shakeX, 4.6 + sh.shakeY, sh.shakeZ);
  globe.globePivot.rotation.set(sh.rotX, 0, sh.rotZ);

  // Animate Hand-Shaped Force sweeping in at 2.00 s, gripping & shaking, releasing & dissolving by 3.50 s!
  if (sh.handAlpha > 0.005) {
    hand.handGroup.visible = true;
    const approach = 1.0 - THREE.MathUtils.smoothstep(t, 1.98, 2.22);
    const release = THREE.MathUtils.smoothstep(t, 3.08, 3.50);
    hand.handGroup.position.set(
      globe.globePivot.position.x + approach * 5.2 + release * 3.8,
      globe.globePivot.position.y + (GLOBE_CENTER_Y - 4.6) + approach * 3.5 + release * 4.8,
      globe.globePivot.position.z - approach * 2.0 + release * 1.5
    );
    hand.handGroup.rotation.set(sh.rotX * 0.7, -0.32, sh.rotZ * 1.15 - release * 0.22);
    hand.handMeshGroup.position.set(8.85, 2.75, 1.85);
    hand.forceUniforms.uTime.value = t;
    hand.forceUniforms.uIntensity.value = sh.handAlpha;
  } else {
    hand.handGroup.visible = false;
  }

  // Update glass optics & ripples
  globe.glassUniforms.uTime.value = t;
  globe.glassUniforms.uInsideMix.value = cam.insideMix;
  globe.glassUniforms.uRippleStrength.value = sh.ripple;
  globe.glassUniforms.uOpacity.value = 1.0;

  // Warm outer glow halo pulses softly as the whole globe glows at the finale (26..28s)!
  const finaleGlow = THREE.MathUtils.smoothstep(t, 24.5, 27.6);
  globe.globeHaloMat.opacity = (0.34 + finaleGlow * 0.22) * (1.0 - cam.insideMix * 0.92);

  // Update miniature city (trams, people, skaters, snow burst, clock hands, chimney smoke!)
  city.updateCity(t);

  // Project exact screen-space center & radius using cameraRight vector for pixel-accurate crystal lens warp!
  const gCenterWorld = new THREE.Vector3(
    globe.globePivot.position.x,
    globe.globePivot.position.y + (GLOBE_CENTER_Y - 4.6),
    globe.globePivot.position.z
  );
  const gProj = gCenterWorld.clone().project(camera);
  const cUVx = gProj.x * 0.5 + 0.5;
  const cUVy = gProj.y * 0.5 + 0.5;
  cinePass.uniforms.uGlobeCenterUV.value.set(cUVx, cUVy);
  const camRight = new THREE.Vector3(1, 0, 0).applyQuaternion(camera.quaternion);
  const distToGlobe = camera.position.distanceTo(gCenterWorld);
  let rUV = 0.0;
  if (distToGlobe > 8.2) {
    const tanRad = 7.98 / Math.sqrt(distToGlobe * distToGlobe - 7.98 * 7.98);
    const edgeProj = gCenterWorld.clone().addScaledVector(camRight, 7.98 * (1.0 / Math.sqrt(1.0 + tanRad * tanRad))).project(camera);
    const dx = ((edgeProj.x * 0.5 + 0.5) - cUVx) * (16.0 / 9.0);
    const dy = (edgeProj.y * 0.5 + 0.5) - cUVy;
    rUV = Math.hypot(dx, dy);
  }
  cinePass.uniforms.uGlobeRadiusUV.value = Math.min(rUV, 1.35);

  // Subtle velocity-based cinema motion blur (delicate silky streak, keeps snowflakes sharp!)
  const blurStrength = Math.min(0.0011, sh.camJitter * 0.011 + cam.crossing * 0.0012);
  cinePass.uniforms.uMotionBlur.value = blurStrength;
  cinePass.uniforms.uBlurDir.value.set(
    sh.camJitter > 0.01 ? 1.0 : 0.7,
    sh.camJitter > 0.01 ? 0.15 : 0.7
  ).normalize();

  // Post-process cinematic shader uniforms
  cinePass.uniforms.uTime.value = t;
  cinePass.uniforms.uCrossing.value = cam.crossing;
  cinePass.uniforms.uInsideMix.value = cam.insideMix;
  // Gentle fade to pure black from 28.0s to 30.0s!
  const fade = t <= 28.0 ? 1.0 : 1.0 - THREE.MathUtils.smoothstep(t, 28.0, DURATION);
  cinePass.uniforms.uFade.value = fade;

  // Update optical Depth-of-Field focus distance dynamically to track hero subject!
  bokehPass.uniforms['focus'].value = cam.focus;
  // Slightly shallower aperture inside the miniature city for authentic tilt-shift film scale!
  bokehPass.uniforms['aperture'].value = THREE.MathUtils.lerp(0.00009, 0.00042, cam.insideMix);
  bokehPass.uniforms['maxblur'].value = THREE.MathUtils.lerp(0.0028, 0.0046, cam.insideMix);

  // Subtle selective bloom — keeps Roman numerals, burgundy tram & snowy roofs razor crisp!
  bloomPass.strength = 0.22 + cam.insideMix * 0.06 + cam.crossing * 0.14 + sh.ripple * 0.04;
}

function renderAt(t) {
  updateScene(t);
  composer.render();
}

// Render initial frame so canvas is live immediately
renderAt(0.0);

// Expose offline deterministic capture hooks for Playwright + FFmpeg pipeline
window.__DURATION = DURATION;
window.__WIDTH = W;
window.__HEIGHT = H;
window.__renderAt = renderAt;
window.__audit = () => {
  const res = auditCameraClearances(city.colliders);
  const tramPts = [];
  for (const t of [6.0, 7.0, 8.0, 9.0, 10.0]) {
    const u = ((0.175 + (t - 8.0) * 0.036) % 1 + 1) % 1;
    const p = city.tramCurve.getPointAt(u);
    tramPts.push({ t, x: +p.x.toFixed(2), z: +p.z.toFixed(2) });
  }
  // Compute EXACT frame numbers for every updated side-by-side beat!
  let enterFrame = null, exitFrame = null, riseFrame = null;
  for (let f = 0; f < 900; f++) {
    const t = f / 30;
    const c = sampleCamera(t);
    if (enterFrame === null && t > 2.2 && c.dist <= 8.0) enterFrame = { f, t: +t.toFixed(3), dist: +c.dist.toFixed(3) };
    if (enterFrame !== null && exitFrame === null && t > 20.0 && c.dist >= 8.0) exitFrame = { f, t: +t.toFixed(3), dist: +c.dist.toFixed(3) };
    if (riseFrame === null && t > 21.0 && c.pos.y >= 6.35) riseFrame = { f, t: +t.toFixed(3), y: +c.pos.y.toFixed(3) };
  }
  return { ...res, tramPts, beats: { pushEnd: { f: 60, t: 2.0 }, shakeWindow: 'f60–f105 (2.00–3.50s)', enterGlass: enterFrame, riseRooftops: riseFrame, exitGlass: exitFrame, fadeStart: { f: 840, t: 28.0 }, fadeEnd: { f: 899, t: 29.967 } }, colliderCount: city.colliders.length };
};

window.__readFrameRGBA = (t) => {
  renderAt(t);
  const gl = renderer.getContext();
  const buf = new Uint8Array(W * H * 4);
  gl.readPixels(0, 0, W, H, gl.RGBA, gl.UNSIGNED_BYTE, buf);
  return buf;
};

window.__uploadFrame = async (t, url) => {
  const buf = window.__readFrameRGBA(t);
  const res = await fetch(url, {
    method: 'POST',
    body: buf,
    headers: { 'Content-Type': 'application/octet-stream' },
  });
  if (!res.ok) throw new Error('Frame upload failed: ' + res.status);
};

window.__ready = true;
