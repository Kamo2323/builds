// World in a bottle. A 12 second looping real-time scene.
// Every texture in assets/tex is a Nano Banana 3 image. Geometry, motion and light are code.
import * as THREE from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { Pass, FullScreenQuad } from 'three/addons/postprocessing/Pass.js';
import { loadTextures, makeRig, std } from './world.js';

const W = 1920, H = 1080, LOOP = 12, TAU = Math.PI * 2;
const WL = -0.3;            // water level inside the bottle
const DESK_Y = -1.045;      // desk surface under the bottle
const params = new URLSearchParams(location.search);
const REFL = 1;             // layer of everything the sea reflects
// query options: cam=px,py,pz,tx,ty,tz,fov replaces the camera path; refl=0 turns off the planar reflection;
// refract=0 turns off the glass refraction; standin=1 skips ship.js and island.js
const OPT = { refl: params.get('refl') !== '0', refract: params.get('refract') !== '0', standin: params.get('standin') === '1',
  cam: params.has('cam') ? params.get('cam').split(',').map(Number) : null };

// ---------------------------------------------------------------- helpers
const rad = (d) => (d * Math.PI) / 180;
const clamp = (x, a, b) => Math.min(b, Math.max(a, x));
const smooth = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
const wrapT = (t) => ((t % LOOP) + LOOP) % LOOP;
const fract = (x) => x - Math.floor(x);
function rng(seed) { return () => { seed = (seed + 0x6d2b79f5) | 0; let t = Math.imul(seed ^ (seed >>> 15), 1 | seed); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
const g5 = (x) => x.toFixed(5);
const v2 = (x, y) => `vec2(${g5(x)}, ${g5(y)})`;

// inner radius of the bottle along its axis (the axis is world x)
function profR(x) {
  if (x < -2.0) return 0;
  if (x < -1.86) return 0.86 + Math.sqrt(Math.max(0.14 * 0.14 - (x + 1.86) * (x + 1.86), 0));
  if (x < 1.5) return 1;
  if (x < 2.35) return 0.3 + 0.7 * (0.5 + 0.5 * Math.cos((Math.PI * (x - 1.5)) / 0.85));
  return 0.3;
}

// ---------------------------------------------------------------- waves
// The swell runs in JS (ship motion, spray timing, camera clearance) and in GLSL (sea, water body, rain, spray). Both use WAVES.
// Each wave is a * (2 s^2 - 1) with s = 0.5 + 0.5 sin(phase): sharp crests and wide troughs.
const norm = ([a, dx, dz, l, n, p]) => { const m = Math.hypot(dx, dz); return [a, dx / m, dz / m, TAU / l, (TAU * n) / LOOP, p]; };
const WAVES = [
  // amp, dirx, dirz, wavelength, cycles per loop, phase
  [0.068, 1.0, 0.25, 1.05, 5, 0.0],
  [0.042, 0.9, -0.5, 0.62, 7, 1.3],
  [0.026, 0.6, 0.8, 0.37, 10, 2.1],
  [0.015, 1.0, -0.1, 0.23, 13, 4.0],
  [0.009, -0.5, 1.0, 0.15, 17, 0.7],
].map(norm);
// ripples that only bend the sea's normal (GLSL only)
const DETAIL = [
  [0.006, 0.3, -1.0, 0.095, 22, 2.9], [0.0042, 0.8, 0.6, 0.066, 27, 5.1], [0.0028, -0.9, 0.3, 0.046, 33, 1.1],
  [0.002, 0.2, 0.95, 0.033, 40, 3.3], [0.0014, -0.6, -0.8, 0.024, 47, 0.4], [0.001, 0.95, -0.3, 0.017, 55, 2.2],
].map(norm);
const [, D1x, D1z, K1, W1, P1] = WAVES[0];

function waveH(x, z, t) {
  let h = 0;
  for (const [a, dx, dz, k, w, p] of WAVES) { const s = Math.sin((x * dx + z * dz) * k - w * t + p) * 0.5 + 0.5; h += a * (s * s * 2 - 1); }
  return h;
}
// fraction of the main swell's cycle since its crest passed (x, z): 0 when a crest arrives
const crestPhase = (x, z) => fract((Math.PI / 2 - K1 * (x * D1x + z * D1z) - P1) / TAU);

const GLSL_COMMON = /* glsl */ `
  const float TAU = 6.28318530718;
  const float WL = ${g5(WL)};
  float profR(float x){
    if (x < -2.0) return 0.0;
    if (x < -1.86) return 0.86 + sqrt(max(0.0196 - (x + 1.86) * (x + 1.86), 0.0));
    if (x < 1.5) return 1.0;
    if (x < 2.35) return 0.3 + 0.7 * (0.5 + 0.5 * cos(3.14159265 * (x - 1.5) / 0.85));
    return 0.3;
  }
  float wv(vec2 p, vec2 d, float k, float w, float ph, float t){
    float s = sin(dot(p, d) * k - w * t + ph) * 0.5 + 0.5;
    return s * s * 2.0 - 1.0;
  }
  float waveH(vec2 p, float t){
    float h = 0.0;
${WAVES.map(([a, dx, dz, k, w, p]) => `    h += ${g5(a)} * wv(p, ${v2(dx, dz)}, ${g5(k)}, ${g5(w)}, ${g5(p)}, t);`).join('\n')}
    return h;
  }
  // height and gradient of the swell, plus how much whitecap and trailing foam the three big waves make here
  vec3 waveG(vec2 p, float t, out float cap, out float trail){
    vec3 g = vec3(0.0); float th, s, c; cap = 0.0; trail = 0.0;
${WAVES.map(([a, dx, dz, k, w, p], i) => `    th = dot(p, ${v2(dx, dz)}) * ${g5(k)} - ${g5(w)} * t + ${g5(p)}; s = sin(th) * 0.5 + 0.5; c = cos(th);
    g.x += ${g5(a)} * (s * s * 2.0 - 1.0); g.yz += ${g5(2 * a * k)} * s * c * ${v2(dx, dz)};${i < 3 ? `
    cap += ${g5(a / WAVES[0][0])} * smoothstep(0.82, 1.0, s); trail += ${g5(a / WAVES[0][0])} * smoothstep(0.3, 0.95, s) * smoothstep(-0.2, 0.85, c);` : ''}`).join('\n')}
    return g;
  }
  // gradient of the small ripples, faded out before they alias (px is the size of a pixel on the water)
  vec2 detailG(vec2 p, float t, float px){
    vec2 g = vec2(0.0);
${DETAIL.map(([a, dx, dz, k, w, p]) => `    g += ${g5(a * k)} * cos(dot(p, ${v2(dx, dz)}) * ${g5(k)} - ${g5(w)} * t + ${g5(p)}) * clamp(2.4 - ${g5(k)} * px, 0.0, 1.0) * ${v2(dx, dz)};`).join('\n')}
    return g;
  }
  float hash12(vec2 p){ vec3 p3 = fract(vec3(p.xyx) * 0.1031); p3 += dot(p3, p3.yzx + 33.33); return fract((p3.x + p3.y) * p3.z); }
`;

// additive blending that leaves alpha alone, so additive things can sit in the reflection target
const ADD = { blending: THREE.CustomBlending, blendEquation: THREE.AddEquation, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor };

// ---------------------------------------------------------------- renderer
const stage = document.getElementById('stage');
const cursorEl = document.getElementById('cursor');
const renderer = new THREE.WebGLRenderer({ antialias: false, powerPreference: 'high-performance', preserveDrawingBuffer: true });
renderer.setPixelRatio(1);
renderer.setSize(W, H, false);
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.05;
stage.prepend(renderer.domElement);
function fit() {
  const s = Math.min(innerWidth / W, innerHeight / H);
  stage.style.transform = `scale(${s}) translate(-50%, -50%)`;
}
addEventListener('resize', fit); fit();

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x010203);
const FOG_COL = new THREE.Color(0x2a3a47);
scene.fog = new THREE.FogExp2(FOG_COL, 0);
const camera = new THREE.PerspectiveCamera(30, W / H, 0.02, 200);
scene.add(camera);

// ---------------------------------------------------------------- textures
const loader = new THREE.TextureLoader();
const maxAniso = renderer.capabilities.getMaxAnisotropy();
function tex(file, { wrap = THREE.ClampToEdgeWrapping, srgb = true } = {}) {
  return new Promise((res, rej) => loader.load(`assets/tex/${file}`, (t) => {
    t.wrapS = t.wrapT = wrap;
    t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace;
    t.anisotropy = maxAniso;
    res(t);
  }, undefined, rej));
}

const U = { time: { value: 0 }, flash: { value: 0 }, flashPos: { value: new THREE.Vector3() }, lampPos: { value: new THREE.Vector3(0.5, 0.57, -0.25) },
  beamDir: { value: new THREE.Vector3(1, 0, 0) }, inside: { value: 0 }, fog: { value: 0 }, fogCol: { value: FOG_COL } };

// ---------------------------------------------------------------- stand-ins, used while ship.js or island.js is missing or broken
function uvScale(g, sx, sy) { const a = g.attributes.uv; for (let i = 0; i < a.count; i++) a.setXY(i, a.getX(i) * sx, a.getY(i) * sy); return g; }
function adder(group) {
  return (geo, mat, x = 0, y = 0, z = 0) => { const m = new THREE.Mesh(geo, mat); m.position.set(x, y, z); m.castShadow = m.receiveShadow = true; group.add(m); return m; };
}
function standInShip(T) {
  const group = new THREE.Group(), add = adder(group);
  const hull = new THREE.BoxGeometry(0.78, 0.17, 0.2, 24, 6, 6), P = hull.attributes.position;
  for (let i = 0; i < P.count; i++) {
    const x = P.getX(i), y = P.getY(i), u = x / 0.39;
    const taper = (1 - Math.pow(Math.max(u, 0), 2) * 0.92) * (1 - 0.25 * Math.pow(Math.max(-u, 0), 4));
    const keel = 0.45 + 0.55 * clamp((y + 0.085) / 0.17, 0, 1);
    P.setXYZ(i, x, y + 0.015 + 0.035 * u * u * (y > 0 ? 1 : 0.3), P.getZ(i) * taper * keel);
  }
  hull.computeVertexNormals();
  add(uvScale(hull, 4, 1), std(T, 'hullwood', { roughness: 0.6 }));
  add(uvScale(new THREE.BoxGeometry(0.7, 0.008, 0.17), 3, 1), std(T, 'deckwood'), -0.01, 0.1, 0);
  const wood = std(T, 'paintwood'), sail = std(T, 'sail', { side: THREE.DoubleSide, roughness: 0.9 });
  [[0.2, 0.5], [-0.02, 0.58], [-0.24, 0.45]].forEach(([x, h]) => {
    add(new THREE.CylinderGeometry(0.006, 0.009, h, 8), wood, x, 0.1 + h / 2, 0);
    [0.22, 0.4, 0.55].forEach((f, j) => {
      if (f * h > h - 0.05) return;
      const w = 0.2 - j * 0.045, sh = 0.13 - j * 0.03;
      const g = new THREE.PlaneGeometry(w, sh, 8, 4).rotateY(Math.PI / 2), A = g.attributes.position;
      for (let i = 0; i < A.count; i++) { const z = A.getZ(i) / (w / 2), y = A.getY(i) / (sh / 2); A.setX(i, 0.03 * (1 - z * z) * (1 - 0.4 * y * y)); }
      g.computeVertexNormals();
      add(g, sail, x + 0.008, 0.1 + 0.06 + h * f + j * 0.02, 0);
    });
  });
  add(new THREE.CylinderGeometry(0.004, 0.007, 0.26, 8).rotateZ(-1.2), wood, 0.47, 0.15, 0);
  const lantern = new THREE.MeshStandardMaterial({ color: 0x2a1500, emissive: 0xffa040, emissiveIntensity: 6 });
  add(new THREE.SphereGeometry(0.012, 12, 8), lantern, -0.4, 0.16, 0.05); add(new THREE.SphereGeometry(0.012, 12, 8), lantern, -0.4, 0.16, -0.05);
  return { group, update() {}, length: 0.9, beam: 0.21 };
}
function standInIsland(T) {
  const group = new THREE.Group(), add = adder(group);
  const bump = (x, y, z) => 0.12 * Math.sin(3.1 * x + 1.7 * z) * Math.cos(2.3 * y + 0.4 * x) + 0.07 * Math.sin(7.3 * x - 5.1 * z + 2.2 * y);
  const lump = (g, sx, sy, sz, dy) => { const A = g.attributes.position; for (let i = 0; i < A.count; i++) { const x = A.getX(i), y = A.getY(i), z = A.getZ(i), k = 1 + bump(x, y, z); A.setXYZ(i, x * k * sx, y * k * sy + dy, z * k * sz); } g.computeVertexNormals(); return g; };
  add(uvScale(lump(new THREE.IcosahedronGeometry(1, 5), 0.62, 0.3, 0.42, -0.05), 5, 3), std(T, 'rock', { roughness: 0.55 }));
  add(uvScale(lump(new THREE.SphereGeometry(1, 48, 12, 0, TAU, 0, 0.75), 0.5, 0.3, 0.33, 0.0), 4, 2), std(T, 'grass'));
  const top = (x, z) => Math.max(0.3 * Math.sqrt(Math.max(1 - (x / 0.5) ** 2 - (z / 0.33) ** 2, 0)), 0.02);
  const LX = 0.25, LZ = -0.05, base = top(LX, LZ) - 0.02;
  add(uvScale(new THREE.CylinderGeometry(0.045, 0.065, 0.42, 32), 3, 4), std(T, 'plaster'), LX, base + 0.21, LZ);
  add(new THREE.CylinderGeometry(0.072, 0.072, 0.012, 32), std(T, 'iron', { metalness: 0.6, roughness: 0.4 }), LX, base + 0.425, LZ);
  add(new THREE.CylinderGeometry(0.035, 0.035, 0.05, 16), new THREE.MeshStandardMaterial({ color: 0x302000, emissive: 0xffc070, emissiveIntensity: 8 }), LX, base + 0.455, LZ);
  add(new THREE.ConeGeometry(0.05, 0.06, 24), std(T, 'iron', { metalness: 0.6, roughness: 0.4 }), LX, base + 0.51, LZ);
  const fac = std(T, 'facades'), roof = std(T, 'roof');
  [[-0.3, 0.05], [-0.18, 0.16], [-0.05, 0.08], [0.05, 0.2], [-0.33, -0.12], [0.12, -0.15]].forEach(([x, z], i) => {
    const w = 0.08 + 0.02 * (i % 2), h = 0.07 + 0.015 * (i % 3), y = top(x, z) - 0.02;
    add(uvScale(new THREE.BoxGeometry(w, h, w * 0.8), 0.5, 0.5), fac, x, y + h / 2, z).rotation.y = i * 0.7;
    add(uvScale(new THREE.CylinderGeometry(0.001, w * 0.78, 0.05, 4, 1).rotateY(Math.PI / 4), 2, 1), roof, x, y + h + 0.025, z).rotation.y = i * 0.7;
  });
  return { group, update() {}, lampPos: new THREE.Vector3(LX, base + 0.455, LZ), shore: [[-0.35, 0.05, 0.3], [0.05, -0.1, 0.36], [0.38, 0.06, 0.28], [0.05, 0.2, 0.26]] };
}
async function loadModel(name, T, fallback) {
  if (!OPT.standin) {
    try {
      const mod = await import(`./${name}.js`);
      const o = mod.build(T);
      if (!o || !o.group) throw new Error('build() returned no group');
      o.update?.(0);
      o.real = true; return o;
    } catch (e) { console.warn(`[stand-in] ${name}.js: ${(e && e.message) || e}`); }
  }
  const o = fallback(T); o.real = false; return o;
}
function safeUpdate(m, t) {
  if (!m.update || m.broken) return;
  try { m.update(t); } catch (e) { m.broken = true; console.warn(`[model] update failed: ${(e && e.message) || e}`); }
}

// glass refraction: copies the scene, then draws the front glass on top, sampling the copy behind it
class GlassPass extends Pass {
  constructor(glassScene, cam, uniforms) {
    super();
    this.gs = glassScene; this.cam = cam; this.u = uniforms;
    this.copy = new FullScreenQuad(new THREE.ShaderMaterial({ uniforms: { tDiffuse: { value: null } }, depthTest: false, depthWrite: false,
      vertexShader: `varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }`,
      fragmentShader: `uniform sampler2D tDiffuse; varying vec2 vUv; void main(){ gl_FragColor = texture2D(tDiffuse, vUv); }` }));
  }
  render(renderer, writeBuffer, readBuffer) {
    this.copy.material.uniforms.tDiffuse.value = readBuffer.texture;
    this.u.tScene.value = readBuffer.texture;
    renderer.setRenderTarget(this.renderToScreen ? null : writeBuffer);
    renderer.clear();
    this.copy.render(renderer);
    const ac = renderer.autoClear; renderer.autoClear = false;
    renderer.render(this.gs, this.cam);
    renderer.autoClear = ac;
  }
}

async function build() {
  const manifest = await (await fetch('assets/tex/manifest.json')).json();
  const M = THREE.MirroredRepeatWrapping, RP = THREE.RepeatWrapping;
  const [T, [tBooks, tLamp, tMap, tLightning, tSky, tRoom, tDesk, tFoam, tCaustics, tDrops, tRain, tCork, tSpray]] = await Promise.all([loadTextures(renderer), Promise.all([
    tex('books.png'), tex('lamp.png'), tex('map.png'),
    tex('lightning.jpg'), tex('sky.jpg', { wrap: M }), tex('room.jpg'), tex('desk.jpg', { wrap: M }), tex('foam.jpg', { wrap: RP }),
    tex('caustics.jpg', { wrap: M }), tex('droplets.jpg', { wrap: M }), tex('rain.jpg', { wrap: RP }), tex('cork.jpg', { wrap: M }), tex('spray.jpg'),
  ])]);

  // ---------------------------------------------------------------- room (far backdrop)
  const ENV_ROT = rad(params.has('env') ? +params.get('env') : 196);
  tRoom.wrapS = M; tRoom.wrapT = THREE.ClampToEdgeWrapping;
  const envUniforms = { uEnv: { value: tRoom }, uEnvRot: { value: ENV_ROT } };
  const GLSL_ENV = /* glsl */ `
    uniform sampler2D uEnv; uniform float uEnvRot;
    vec3 envSample(vec3 d){
      float c = cos(-uEnvRot), s = sin(-uEnvRot);
      vec3 l = vec3(c * d.x + s * d.z, d.y, -s * d.x + c * d.z);
      float phi = atan(l.z, -l.x); if (phi < 0.0) phi += TAU;
      float v = 1.0 - acos(clamp(l.y, -1.0, 1.0)) / 3.14159265;
      vec2 uv = vec2(phi / TAU * 2.0, (v - 0.5) * 1.78 + 0.5);
      return texture2D(uEnv, uv).rgb;
    }`;
  const room = new THREE.Mesh(new THREE.SphereGeometry(90, 64, 32), new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, uniforms: { ...envUniforms, uFlash: U.flash, uInside: U.inside },
    vertexShader: `varying vec3 vDir; void main(){ vDir = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
    fragmentShader: `${GLSL_COMMON} ${GLSL_ENV} varying vec3 vDir; uniform float uFlash, uInside;
      void main(){ vec3 d = normalize(vDir); vec3 c = envSample(d) * 0.55 * (1.0 - 0.72 * uInside); c *= smoothstep(-0.25, 0.1, d.y) * 0.85 + 0.15; c += vec3(0.02, 0.03, 0.05) * uFlash; gl_FragColor = vec4(c, 1.0); }`,
  }));
  room.renderOrder = -20; scene.add(room);

  // ---------------------------------------------------------------- desk
  const desk = new THREE.Mesh(new THREE.PlaneGeometry(160, 160).rotateX(-Math.PI / 2), new THREE.ShaderMaterial({
    uniforms: { ...envUniforms, uMap: { value: tDesk }, uCaustics: { value: tCaustics }, uTime: U.time, uFlash: U.flash, uLamp: U.lampPos, uBeam: U.beamDir },
    vertexShader: `varying vec3 vW; void main(){ vec4 w = modelMatrix * vec4(position, 1.0); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }`,
    fragmentShader: /* glsl */ `${GLSL_COMMON} ${GLSL_ENV}
      uniform sampler2D uMap, uCaustics; uniform float uTime, uFlash; uniform vec3 uLamp, uBeam; varying vec3 vW;
      float sdSeg(vec2 p, vec2 a, vec2 b){ vec2 pa = p - a, ba = b - a; float h = clamp(dot(pa, ba) / dot(ba, ba), 0.0, 1.0); return length(pa - ba * h); }
      void main(){
        vec2 p = vW.xz;
        vec3 wood = texture2D(uMap, p / 7.0).rgb;
        wood = pow(wood, vec3(1.25)) * 0.9;
        float sd = sdSeg(p, vec2(-1.9, 0.0), vec2(1.6, 0.0));
        float sdN = sdSeg(p, vec2(1.6, 0.0), vec2(3.2, 0.0));
        // warm pool from the desk lamp on the left, cool spill from the window on the right
        vec2 lp = p - vec2(-2.4, -5.4);
        vec3 light = vec3(1.0, 0.56, 0.24) * 1.5 / (1.0 + 0.06 * dot(lp, lp));
        light += vec3(0.10, 0.16, 0.26) * 0.22 * smoothstep(-6.0, 14.0, p.x);
        light += vec3(0.035, 0.036, 0.042);
        // soft contact shadow under the glass
        float sh = min(smoothstep(0.15, 1.5, sd), smoothstep(0.05, 0.6, sdN));
        light *= 0.22 + 0.78 * sh;
        // the sea glows through the glass onto the wood
        float glow = exp(-sd * sd / 2.2);
        light += vec3(0.05, 0.42, 0.46) * glow * (0.55 + 1.2 * uFlash);
        vec3 col = wood * light;
        // caustics. Two mirrored layers drift against each other and loop every 12 s.
        float ph = uTime / 12.0;
        float c1 = texture2D(uCaustics, p * 0.21 + vec2(2.0 * ph, 0.0)).r;
        float c2 = texture2D(uCaustics, p * 0.27 + vec2(0.3, 0.6) - vec2(0.0, 2.0 * ph)).r;
        float ca = c1 * 0.9 + c2 * 0.6 + c1 * c2 * 3.0;
        vec2 fromLamp = p - uLamp.xz; float fl = length(fromLamp);
        float beam = pow(max(dot(fromLamp / max(fl, 1e-3), normalize(uBeam.xz)), 0.0), 4.0);
        float beamReach = smoothstep(0.6, 1.6, sd + 0.6) * exp(-fl * 0.22);
        col += vec3(1.0, 0.70, 0.34) * (wood * 1.6 + 0.16) * ca * beam * beamReach * 2.4;
        col += vec3(1.0, 0.75, 0.4) * wood * beam * beamReach * 1.3;
        col += vec3(0.10, 0.75, 0.72) * (wood * 1.4 + 0.08) * ca * glow * 0.9 * (1.0 + 1.5 * uFlash);
        // varnish sheen
        vec3 V = normalize(cameraPosition - vW);
        float fr = pow(1.0 - max(V.y, 0.0), 5.0);
        col += envSample(reflect(-V, vec3(0.0, 1.0, 0.0))) * fr * 0.35;
        // falls off into the dark room
        float far = smoothstep(9.0, 45.0, length(p - vec2(0.5, 0.0)));
        col = mix(col, vec3(0.004, 0.005, 0.008), far);
        gl_FragColor = vec4(col, 1.0);
      }`,
  }));
  desk.position.y = DESK_Y; scene.add(desk);

  // ---------------------------------------------------------------- cards (desk props, lightning and spray: flat Nano Banana 3 images that turn to face the camera)
  const cards = [];
  function card(map, width, aspect, pos, o = {}) {
    const h = width / aspect;
    const geo = new THREE.PlaneGeometry(width, h).translate(0, o.anchor === 'center' ? 0 : h / 2, 0);
    const mat = new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, side: THREE.DoubleSide, ...(o.additive ? ADD : { blending: THREE.NormalBlending }),
      uniforms: { uMap: { value: map }, uTint: { value: new THREE.Color(o.tint ?? 0xffffff) }, uGain: { value: o.gain ?? 1 }, uOpacity: { value: o.opacity ?? 1 },
        uFlash: U.flash, uFlashGain: { value: o.flashGain ?? 0 }, uClip: { value: o.clip ? 1 : 0 }, uAdd: { value: o.additive ? 1 : 0 },
        uUV: { value: new THREE.Vector4(o.u0 ?? 0, o.v0 ?? 0, o.u1 ?? 1, o.v1 ?? 1) }, uFlip: { value: o.flip ? 1 : 0 }, uWater: { value: o.water ? 1 : 0 }, uTime: U.time,
        uTop: { value: o.top ?? 9 } },
      vertexShader: `varying vec2 vUv; varying vec3 vW; void main(){ vUv = uv; vec4 w = modelMatrix * vec4(position, 1.0); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }`,
      fragmentShader: /* glsl */ `${GLSL_COMMON}
        uniform sampler2D uMap; uniform vec3 uTint; uniform float uGain, uOpacity, uFlash, uFlashGain, uClip, uAdd, uFlip, uWater, uTime, uTop; uniform vec4 uUV; varying vec2 vUv; varying vec3 vW;
        void main(){
          vec2 uv = vUv; if (uFlip > 0.5) uv.x = 1.0 - uv.x;
          uv = mix(uUV.xy, uUV.zw, uv);
          vec4 t = texture2D(uMap, uv);
          float a = uAdd > 0.5 ? smoothstep(0.0, 0.12, vUv.x) * smoothstep(1.0, 0.88, vUv.x) * smoothstep(1.0, 0.85, vUv.y) : t.a;
          if (uAdd > 0.5) t.rgb = max(t.rgb - 0.035, 0.0) * 1.04;
          if (uClip > 0.5) { float r = length(vW.yz) / max(profR(vW.x), 1e-3); a *= 1.0 - smoothstep(0.86, 0.955, r); }
          if (uWater > 0.5) { a *= smoothstep(-0.035, 0.02, vW.y - (WL + waveH(vW.xz, uTime))); }
          a *= 1.0 - smoothstep(uTop - 0.14, uTop + 0.06, vW.y);
          vec3 c = t.rgb * uTint * uGain;
          c *= 1.0 + uFlash * uFlashGain * vec3(0.75, 0.9, 1.25);
          a *= uOpacity;
          if (a < 0.003) discard;
          gl_FragColor = uAdd > 0.5 ? vec4(c * a, 1.0) : vec4(c, a);
        }`,
    });
    const m = new THREE.Mesh(geo, mat);
    m.position.copy(pos); m.userData = { billboard: o.billboard ?? true, width, height: h };
    m.renderOrder = o.order ?? 0; scene.add(m); cards.push(m); return m;
  }

  // ---------------------------------------------------------------- props on the desk
  card(tLamp, 3.3, manifest.lamp.aspect, new THREE.Vector3(-3.7, DESK_Y, -6.6), { gain: 0.9, order: -10 });
  card(tBooks, 3.4, manifest.books.aspect, new THREE.Vector3(7.4, DESK_Y, -6.4), { gain: 0.5, tint: 0xffd9b0, order: -10 });
  const map = new THREE.Mesh(new THREE.PlaneGeometry(4.6, 4.6 / manifest.map.aspect).rotateX(-Math.PI / 2), new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, uniforms: { uMap: { value: tMap }, uCaustics: { value: tCaustics }, uTime: U.time, uLamp: U.lampPos, uBeam: U.beamDir, uFlash: U.flash },
    vertexShader: `varying vec2 vUv; varying vec3 vW; void main(){ vUv = uv; vec4 w = modelMatrix * vec4(position, 1.0); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }`,
    fragmentShader: /* glsl */ `uniform sampler2D uMap, uCaustics; uniform float uTime, uFlash; uniform vec3 uLamp, uBeam; varying vec2 vUv; varying vec3 vW;
      void main(){ vec4 t = texture2D(uMap, vUv); vec2 p = vW.xz; float ph = uTime / 12.0;
        float c1 = texture2D(uCaustics, p * 0.21 + vec2(2.0 * ph, 0.0)).r; float c2 = texture2D(uCaustics, p * 0.27 + vec2(0.3, 0.6) - vec2(0.0, 2.0 * ph)).r;
        float ca = c1 * 0.9 + c2 * 0.6 + c1 * c2 * 3.0; vec2 fl = p - uLamp.xz; float d = length(fl);
        float beam = pow(max(dot(fl / max(d, 1e-3), normalize(uBeam.xz)), 0.0), 5.0) * exp(-d * 0.22);
        vec3 light = vec3(0.05, 0.045, 0.045) + vec3(1.0, 0.72, 0.36) * beam * (0.5 + 1.6 * ca) + vec3(0.03, 0.05, 0.08) * uFlash;
        gl_FragColor = vec4(t.rgb * light, t.a); }`,
  }));
  map.position.set(5.3, DESK_Y + 0.012, 2.1); map.rotation.y = rad(-24); map.renderOrder = -9; scene.add(map);

  // ---------------------------------------------------------------- bottle glass
  const pts = [];
  const P = (r, x) => pts.push(new THREE.Vector2(r, x));
  P(0.0, -1.94); P(0.3, -1.96); P(0.6, -2.0); P(0.82, -2.03);
  for (let i = 0; i <= 8; i++) { const a = (-Math.PI / 2) + (i / 8) * (Math.PI / 2); P(0.89 + 0.14 * Math.cos(a), -1.89 + 0.14 * Math.sin(a)); }
  for (let i = 0; i <= 30; i++) { const x = 1.5 + (i / 30) * 0.85; P(profR(x) + 0.03, x); }
  P(0.33, 2.95); P(0.355, 2.99); P(0.39, 3.03); P(0.395, 3.1); P(0.37, 3.15); P(0.3, 3.17); P(0.27, 3.15); P(0.27, 3.0);
  // fix the base corner arc (bottom rim to side wall)
  for (let i = 0; i <= 8; i++) { const a = (i / 8) * (Math.PI / 2); pts[4 + i].set(0.89 + 0.14 * Math.sin(a), -1.89 - 0.14 * Math.cos(a)); }
  const glassGeo = new THREE.LatheGeometry(pts, 128).rotateZ(-Math.PI / 2);
  const glassMat = (side, refract) => new THREE.ShaderMaterial({
    transparent: !refract, depthWrite: false, side, ...(refract ? { blending: THREE.NoBlending } : { blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor }),
    uniforms: { ...envUniforms, uDrops: { value: tDrops }, uFlash: U.flash, uFlashPos: U.flashPos, uLamp: U.lampPos, uBeam: U.beamDir, uFront: { value: side === THREE.FrontSide ? 1 : 0 }, uInside: U.inside,
      tScene: { value: null }, uRes: { value: new THREE.Vector2(W, H) }, uRefract: { value: refract ? 1 : 0 } },
    vertexShader: `varying vec3 vW, vN; void main(){ vec4 w = modelMatrix * vec4(position, 1.0); vW = w.xyz; vN = normalize(mat3(modelMatrix) * normal); gl_Position = projectionMatrix * viewMatrix * w; }`,
    fragmentShader: /* glsl */ `${GLSL_COMMON} ${GLSL_ENV}
      uniform sampler2D uDrops, tScene; uniform float uFlash, uFront, uInside, uRefract; uniform vec2 uRes; uniform vec3 uFlashPos, uLamp, uBeam; varying vec3 vW, vN;
      void main(){
        vec3 V = normalize(cameraPosition - vW);
        vec3 N = normalize(vN); if (dot(N, V) < 0.0) N = -N;
        // moulded rings in the thick base
        float rr = length(vW.yz);
        float baseT = 1.0 - smoothstep(-1.97, -1.84, vW.x);
        if (vW.x < -1.9) { float w = sin(rr * 46.0) * 0.03 * (1.0 - 0.8 * uInside); N = normalize(N + vec3(0.0, vW.y, vW.z) / max(rr, 1e-3) * w); }
        float ndv = max(dot(N, V), 0.0);
        float fres = 0.035 + 0.965 * pow(1.0 - ndv, 3.2);
        vec3 R = reflect(-V, N);
        float calm = 1.0 - 0.78 * uInside;
        float baseK = 1.0 - 0.62 * baseT;
        vec3 col = envSample(R) * fres * 2.2 * calm * baseK;
        // two long studio highlights: warm lamp on the left, cool window on the right
        float s1 = pow(max(dot(R, normalize(vec3(-0.62, 0.66, 0.42))), 0.0), 140.0);
        float s2 = pow(max(dot(R, normalize(vec3(0.35, 0.85, -0.4))), 0.0), 420.0);
        float s3 = pow(max(dot(R, normalize(vec3(-0.2, 0.9, 0.38))), 0.0), 60.0);
        col += (vec3(1.0, 0.8, 0.55) * s1 * 1.1 + vec3(0.7, 0.86, 1.0) * s2 * 1.7 + vec3(0.55, 0.7, 0.8) * s3 * 0.16) * calm * calm * baseK * smoothstep(0.9, 3.6, length(cameraPosition - vW));
        // light from inside: the lighthouse lamp and the lightning rake across the glass
        vec3 toL = uLamp - vW; float dl = length(toL);
        float beamHit = pow(max(dot(normalize(-toL), normalize(uBeam)), 0.0), 26.0);
        col += vec3(1.0, 0.72, 0.38) * beamHit * (0.10 + 0.9 * fres) * 0.9 * baseK;
        float df = length(uFlashPos - vW);
        col += vec3(0.55, 0.7, 1.0) * uFlash * (0.03 + 0.5 * fres) / (0.4 + df * df);
        // condensation
        float ang = atan(vW.y, vW.z);
        vec2 duv = vec2(vW.x * 0.52, ang / TAU * 2.6);
        float dr = texture2D(uDrops, duv).r;
        dr = smoothstep(0.10, 0.85, dr);
        float upper = smoothstep(-0.55, 0.35, vW.y) * step(-1.95, vW.x) * step(vW.x, 2.2);
        vec3 dropLight = vec3(0.16, 0.2, 0.22) + vec3(1.0, 0.75, 0.42) * beamHit * 1.4 + vec3(0.6, 0.75, 1.0) * uFlash * 1.2 / (0.5 + df * df) + envSample(R) * 0.8;
        col += dr * upper * dropLight * (0.35 + 0.65 * uFront) * 1.5 * calm;
        float a = 0.015 + 0.30 * pow(1.0 - ndv, 2.2);
        if (vW.x < -1.9) a += 0.02 * calm;
        vec3 tint = vec3(0.012, 0.05, 0.05);
        if (uRefract > 0.5) {
          // thick glass: the interior seen through the wall is bent along the surface normal, most at the rims and in the base
          vec2 suv = gl_FragCoord.xy / uRes;
          vec3 Nv = normalize((viewMatrix * vec4(N, 0.0)).xyz);
          float rim = pow(1.0 - ndv, 2.2);
          float k = 0.002 + 0.024 * rim + 0.016 * baseT;
          vec2 off = -Nv.xy * k * vec2(1.0, uRes.x / uRes.y);
          // a little extra wobble from the drops
          off += (dr - 0.5) * 0.002 * upper;
          vec3 refr = vec3(texture2D(tScene, suv + off * 1.1).r, texture2D(tScene, suv + off).g, texture2D(tScene, suv + off * 0.9).b);
          refr *= mix(vec3(1.0), vec3(0.72, 0.9, 0.88), min(1.0, rim * 0.9 + 0.4 * baseT));
          // a bright line just inside the rim, where light runs along the wall
          col += vec3(0.5, 0.62, 0.66) * smoothstep(0.55, 0.8, 1.0 - ndv) * (1.0 - smoothstep(0.86, 0.97, 1.0 - ndv)) * 0.05 * calm;
          dr *= 1.0;
          gl_FragColor = vec4(col + tint * a + refr * (1.0 - a), 1.0);
        } else {
          gl_FragColor = vec4(col + tint * a, a);
        }
      }`,
  });
  const glassBack = new THREE.Mesh(glassGeo, glassMat(THREE.BackSide, false)); glassBack.renderOrder = -6; scene.add(glassBack);
  const glassFrontMat = glassMat(THREE.FrontSide, OPT.refract);
  const glassFront = new THREE.Mesh(glassGeo, glassFrontMat); glassFront.renderOrder = 50;
  const glassScene = new THREE.Scene();
  if (OPT.refract) glassScene.add(glassFront); else scene.add(glassFront);

  // cork
  const cork = new THREE.Mesh(new THREE.CylinderGeometry(0.31, 0.255, 0.62, 48, 1).rotateZ(-Math.PI / 2), new THREE.ShaderMaterial({
    uniforms: { uMap: { value: tCork }, uFlash: U.flash, uLamp: U.lampPos, uBeam: U.beamDir },
    vertexShader: `varying vec3 vW, vN; varying vec2 vUv; void main(){ vUv = uv; vec4 w = modelMatrix * vec4(position, 1.0); vW = w.xyz; vN = normalize(mat3(modelMatrix) * normal); gl_Position = projectionMatrix * viewMatrix * w; }`,
    fragmentShader: /* glsl */ `uniform sampler2D uMap; uniform float uFlash; uniform vec3 uLamp, uBeam; varying vec3 vW, vN; varying vec2 vUv;
      void main(){ vec3 N = normalize(vN); vec3 t = texture2D(uMap, vUv * vec2(2.0, 1.0)).rgb;
        vec3 light = vec3(0.03, 0.035, 0.045) + vec3(1.0, 0.6, 0.28) * 0.5 * max(dot(N, normalize(vec3(-0.6, 0.55, 0.3))), 0.0) + vec3(0.2, 0.3, 0.45) * 0.25 * max(dot(N, normalize(vec3(0.6, 0.5, 0.5))), 0.0);
        vec3 toC = normalize(vW - uLamp); light += vec3(1.0, 0.72, 0.38) * pow(max(dot(toC, normalize(uBeam)), 0.0), 14.0) * 1.3;
        light += vec3(0.3, 0.4, 0.6) * uFlash * 0.3;
        gl_FragColor = vec4(t * light, 1.0); }`,
  }));
  cork.position.set(3.22, 0, 0); scene.add(cork);

  // ---------------------------------------------------------------- storm sky on the inside of the back wall
  const SKY_P0 = rad(226), SKY_P1 = rad(-46);
  {
    const nx = 90, nt = 48, pos = [], uv = [], idx = [];
    const p0 = SKY_P0, p1 = SKY_P1;
    for (let i = 0; i <= nx; i++) for (let j = 0; j <= nt; j++) {
      const x = -1.99 + (i / nx) * 4.3, f = j / nt, phi = p0 + (p1 - p0) * f, r = Math.max(profR(x) * 0.972, 0.02);
      pos.push(x, r * Math.sin(phi), r * Math.cos(phi)); uv.push(i / nx, f);
    }
    for (let i = 0; i < nx; i++) for (let j = 0; j < nt; j++) { const a = i * (nt + 1) + j, b = a + nt + 1; idx.push(a, b, a + 1, b, b + 1, a + 1); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setIndex(idx);
    const sky = new THREE.Mesh(g, new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, side: THREE.FrontSide, uniforms: { uMap: { value: tSky }, uFlash: U.flash, uFlashPos: U.flashPos, uTime: U.time },
      vertexShader: `varying vec2 vUv; varying vec3 vW; void main(){ vUv = uv; vW = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
      fragmentShader: /* glsl */ `uniform sampler2D uMap; uniform float uFlash, uTime; uniform vec3 uFlashPos; varying vec2 vUv; varying vec3 vW;
        void main(){
          vec2 uv = vec2(vUv.x * 1.25, 0.04 + (1.0 - abs(2.0 * vUv.y - 1.0)) * 0.93);
          vec3 c = texture2D(uMap, uv).rgb;
          float d = length(uFlashPos.xz - vW.xz);
          c *= 0.62 + uFlash * 1.4 / (0.6 + d * d) * vec3(0.8, 0.9, 1.2);
          float a = (1.0 - smoothstep(0.97, 1.0, vUv.y)) * smoothstep(0.0, 0.03, vUv.y);
          gl_FragColor = vec4(c, a);
        }`,
    }));
    sky.renderOrder = -5; scene.add(sky);
    // close both ends of the storm, each visible from the inside only
    const capMat = (R, uEnd, sgn) => new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, side: THREE.FrontSide, uniforms: { uMap: { value: tSky }, uFlash: U.flash, uP: { value: new THREE.Vector4(R, uEnd, sgn, 0) } },
      vertexShader: `varying vec3 vP; void main(){ vP = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
      fragmentShader: /* glsl */ `uniform sampler2D uMap; uniform float uFlash; uniform vec4 uP; varying vec3 vP;
        void main(){
          // continue the wall's own mapping over the end, so the rim matches it exactly
          float r = length(vP.yz) / uP.x;
          float phi = atan(vP.y, vP.z); if (phi < -1.5708) phi += 6.2831853;
          float f = clamp((phi - ${p0.toFixed(5)}) / (${(p1 - p0).toFixed(5)}), 0.0, 1.0);
          float u = abs(uP.y + uP.z * (1.0 - r) * uP.x * 1.25 / 4.3);
          vec3 c = texture2D(uMap, vec2(u, 0.04 + (1.0 - abs(2.0 * f - 1.0)) * 0.93)).rgb;
          vec3 core = texture2D(uMap, vec2(abs(uP.y + uP.z * 0.2), 0.62)).rgb;
          c = mix(core * 0.8, c, smoothstep(0.12, 0.62, r));
          c *= 0.62 + uFlash * 0.45;
          gl_FragColor = vec4(c, 1.0 - smoothstep(0.96, 1.0, r)); }`,
    });
    const capA = new THREE.Mesh(new THREE.CircleGeometry(0.985, 64).rotateY(Math.PI / 2), capMat(0.985, 0.0, 1)); capA.position.x = -1.955; capA.renderOrder = -5; scene.add(capA);
    const capB = new THREE.Mesh(new THREE.CircleGeometry(0.33, 48).rotateY(-Math.PI / 2), capMat(0.33, 1.25, -1)); capB.position.x = 2.33; capB.renderOrder = -5; scene.add(capB);
  }

  // ---------------------------------------------------------------- the models
  const [ship, island] = await Promise.all([loadModel('ship', T, standInShip), loadModel('island', T, standInIsland)]);
  const SHIP0 = new THREE.Vector3(-0.95, WL, -0.05), SHIP_YAW = -0.18;
  const ISLE0 = new THREE.Vector3(0.78, WL, -0.15), ISLE_S = 1.12;
  // the hull's waterline footprint, measured from the geometry so the wake and the hole in the water fit any model
  const HULL = (() => {
    const L = ship.length ?? 0.9, B = ship.beam ?? 0.22;
    ship.group.updateMatrixWorld(true);
    const inv = new THREE.Matrix4().copy(ship.group.matrixWorld).invert(), m = new THREE.Matrix4(), v = new THREE.Vector3();
    let x0 = Infinity, x1 = -Infinity, zb = 0, sx = Infinity, n = 0;
    ship.group.traverse((o) => {
      const pa = o.isMesh && !o.isInstancedMesh && o.geometry?.attributes?.position;
      if (!pa || o.material?.transparent) return;
      m.multiplyMatrices(inv, o.matrixWorld);
      for (let i = 0; i < pa.count; i++) {
        v.fromBufferAttribute(pa, i).applyMatrix4(m);
        if (Math.abs(v.y) < 0.012 && Math.abs(v.z) < B) { x0 = Math.min(x0, v.x); x1 = Math.max(x1, v.x); zb = Math.max(zb, Math.abs(v.z)); n++; }
        if (v.y > 0.08 && v.y < 0.22 && Math.abs(v.z) < 0.03) sx = Math.min(sx, v.x);
      }
    });
    if (n < 12 || !(x1 > x0)) return { cx: 0, len: L * 0.85, beam: B, sternX: -L * 0.5 };
    return { cx: (x0 + x1) / 2, len: x1 - x0, beam: Math.max(zb * 2, 0.05), sternX: isFinite(sx) ? sx : x0 };
  })();
  const SHIP_L = HULL.len, SHIP_B = HULL.beam;
  scene.add(ship.group, island.group);
  island.group.position.copy(ISLE0); island.group.scale.setScalar(ISLE_S); island.group.updateMatrixWorld(true);
  const lampLocal = island.lampPos ? island.lampPos.clone() : new THREE.Vector3(-0.23, 0.87, -0.05);
  for (const m of [ship, island]) m.group.traverse((o) => o.layers.enable(REFL));
  const rig = makeRig(scene, renderer, T);
  for (const l of [rig.hemi, rig.moon, rig.fill, rig.lamp, rig.beam, rig.flash]) l.layers.enable(REFL);
  // window light spilling onto the town's walls and lanes, so the town reads warm through the glass
  const townC = island.real && island.shore?.length ? island.shore[island.shore.length - 1] : [0.1, 0.15, 0.2];
  const townLight = new THREE.PointLight(0xffa860, 0.09, 0.75, 2);
  townLight.position.copy(island.group.localToWorld(new THREE.Vector3(townC[0], 0.2, townC[1] + 0.08)));
  townLight.layers.enable(REFL); scene.add(townLight);
  renderer.shadowMap.autoUpdate = false;

  // shore circles in world space (x, z, r, used)
  const shore = (island.shore || []).slice(0, 8).map(([x, z, r]) => new THREE.Vector4(x * ISLE_S + ISLE0.x, z * ISLE_S + ISLE0.z, r * ISLE_S, 1));
  while (shore.length < 8) shore.push(new THREE.Vector4(0, 0, 0, 0));

  // ---------------------------------------------------------------- planar reflection of the models, clouds, lamp and lightning
  const reflRT = new THREE.WebGLRenderTarget(W / 2, H / 2, { type: THREE.HalfFloatType });
  const mirrorCam = new THREE.PerspectiveCamera(); mirrorCam.layers.set(REFL);
  const reflMat = new THREE.Matrix4();
  const clipPlane = new THREE.Plane(new THREE.Vector3(0, 1, 0), -(WL - 0.012));
  const _rot = new THREE.Matrix4(), _n = new THREE.Vector3(0, 1, 0), _o = new THREE.Vector3(0, WL, 0), _v = new THREE.Vector3(), _la = new THREE.Vector3(), _tg = new THREE.Vector3();
  const _clear = new THREE.Color();
  function renderReflection() {
    const cp = camera.getWorldPosition(_v.set(0, 0, 0)).clone();
    if (cp.y <= WL + 0.002 || !OPT.refl) return false;
    _rot.extractRotation(camera.matrixWorld);
    _la.set(0, 0, -1).applyMatrix4(_rot).add(cp);
    const view = _o.clone().sub(cp).reflect(_n).negate().add(_o);
    _tg.copy(_o).sub(_la).reflect(_n).negate().add(_o);
    mirrorCam.position.copy(view);
    mirrorCam.up.set(0, 1, 0).applyMatrix4(_rot).reflect(_n);
    mirrorCam.lookAt(_tg);
    mirrorCam.near = camera.near; mirrorCam.far = camera.far;
    mirrorCam.updateMatrixWorld();
    mirrorCam.projectionMatrix.copy(camera.projectionMatrix);
    mirrorCam.projectionMatrixInverse.copy(camera.projectionMatrixInverse);
    reflMat.set(0.5, 0, 0, 0.5, 0, 0.5, 0, 0.5, 0, 0, 0.5, 0.5, 0, 0, 0, 1).multiply(mirrorCam.projectionMatrix).multiply(mirrorCam.matrixWorldInverse);
    const bg = scene.background, fog = scene.fog, ca = renderer.getClearAlpha(); renderer.getClearColor(_clear);
    scene.background = null; scene.fog = null;
    renderer.setClearColor(0x000000, 0);
    renderer.clippingPlanes = [clipPlane];
    renderer.setRenderTarget(reflRT); renderer.clear(); renderer.render(scene, mirrorCam);
    renderer.setRenderTarget(null);
    renderer.clippingPlanes = [];
    renderer.setClearColor(_clear, ca);
    scene.background = bg; scene.fog = fog;
    return true;
  }

  // ---------------------------------------------------------------- sea
  const seaUniforms = { uTime: U.time, uFoam: { value: tFoam }, uFlash: U.flash, uFlashPos: U.flashPos, uLamp: U.lampPos, uBeam: U.beamDir, uSky: { value: tSky },
    uShipPos: { value: new THREE.Vector3() }, uShipDir: { value: new THREE.Vector2(1, 0) }, uShipLB: { value: new THREE.Vector2(SHIP_L, SHIP_B) }, uStern: { value: new THREE.Vector3() },
    uShore: { value: shore }, uRefl: { value: reflRT.texture }, uReflMat: { value: reflMat }, uReflOn: { value: 0 }, uFog: U.fog, uFogCol: U.fogCol, uRainRings: { value: 0 }, uInside: U.inside, uDbg: { value: +(params.get('seadbg') || 0) } };
  const [, D2x, D2z, K2, W2, P2] = WAVES[1];
  // the sea plane's swell is calmer in the lee of the island; waveH itself is unchanged
  const GLSL_SHORE = /* glsl */ `
    uniform vec4 uShore[8];
    float shoreSD(vec2 p, out vec2 sn){
      float sd = 9.0; sn = vec2(1.0, 0.0);
      for (int i = 0; i < 8; i++) {
        vec4 s = uShore[i]; if (s.w < 0.5) continue;
        vec2 dp = p - s.xy; float l = length(dp); float d = l - s.z;
        if (d < sd) { sd = d; sn = dp / max(l, 1e-4); }
      }
      return sd;
    }
    float shoreDamp(float sd){ return mix(0.4, 1.0, smoothstep(-0.03, 0.3, sd)); }`;
  const sea = new THREE.Mesh(new THREE.PlaneGeometry(4.5, 2.0, 420, 190).rotateX(-Math.PI / 2).translate(0.22, 0, 0), new THREE.ShaderMaterial({
    uniforms: seaUniforms,
    vertexShader: `${GLSL_COMMON} ${GLSL_SHORE} uniform float uTime; varying vec3 vW; void main(){ vec3 p = position; vec2 sn; p.y = WL + waveH(p.xz, uTime) * shoreDamp(shoreSD(p.xz, sn)); vW = p; gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.0); }`,
    fragmentShader: /* glsl */ `${GLSL_COMMON} ${GLSL_SHORE}
      uniform float uTime, uFlash, uReflOn, uFog, uRainRings, uInside, uDbg; uniform sampler2D uFoam, uSky, uRefl; uniform vec3 uFlashPos, uLamp, uBeam, uShipPos, uStern, uFogCol;
      uniform vec2 uShipDir, uShipLB; uniform mat4 uReflMat; varying vec3 vW;
      const vec3 MOON = vec3(-0.5432, 0.7407, -0.3951);
      const vec3 LAMP_C = vec3(1.0, 0.68, 0.34);
      vec3 skyRefl(vec3 P0, vec3 R){
        // where the reflected ray meets the painted storm on the bottle wall
        vec2 o = P0.yz, d = R.yz;
        float a = max(dot(d, d), 1e-4), b = dot(o, d), c = dot(o, o) - 0.94;
        float s = (-b + sqrt(max(b * b - a * c, 0.0))) / a;
        vec3 P = P0 + R * s;
        // x comes from where the ray meets the wall; height from the ray's elevation, so low reflections show the bright band on the horizon
        float u = clamp((P.x + 1.99) / 4.3, 0.0, 1.0);
        float el = asin(clamp(R.y, 0.0, 1.0)) / 1.5708;
        vec3 col = texture2D(uSky, vec2(u * 1.25, 0.17 + 0.8 * pow(el, 0.7))).rgb * 1.2;
        float df = length(uFlashPos.xz - P.xz);
        return col * (0.62 + uFlash * 1.4 / (0.6 + df * df) * vec3(0.8, 0.9, 1.2));
      }
      vec2 rainRings(vec2 p, float t){
        vec2 g = vec2(0.0);
        for (int l = 0; l < 2; l++) {
          vec2 q = p * (24.0 + 11.0 * float(l)) + float(l) * 3.7;
          vec2 c = floor(q), f = fract(q) - 0.5;
          float r = hash12(c + 0.37 * float(l));
          vec2 o = vec2(hash12(c + 11.1), hash12(c + 7.7)) - 0.5;
          float ph = fract(t * 2.0 + r);
          vec2 d = f - o * 0.5; float dd = length(d);
          float x = dd - ph * 0.45;
          float ring = sin(x * 48.0) * exp(-x * x * 260.0) * (1.0 - ph) * (1.0 - ph);
          g += d / max(dd, 1e-3) * ring;
        }
        return g * 0.6;
      }
      void main(){
        if (length(vW.yz) > profR(vW.x) * 0.992) discard;
        vec2 p = vW.xz;
        // ship-local coordinates: q.x toward the bow, q.y across
        vec2 rel = p - uShipPos.xz; vec2 q = vec2(dot(rel, uShipDir), dot(rel, vec2(-uShipDir.y, uShipDir.x)));
        float hl = uShipLB.x * 0.5, hb = uShipLB.y * 0.5;
        float e = length(q / vec2(hl * 0.92, hb)) - 1.0;
        if (e < -0.32) discard;   // no water inside the hull
        float cap, trail;
        vec2 sn; float sd = shoreSD(p, sn), damp = shoreDamp(sd);
        vec3 g = waveG(p, uTime, cap, trail) * damp;
        cap *= damp; trail *= damp;
        float h = g.x;
        float crest = smoothstep(-0.03, 0.11, h);
        vec3 toC = cameraPosition - vW; float dist = length(toC); vec3 V = toC / dist;
        float px = length(fwidth(p));
        vec2 grad = g.yz + detailG(p, uTime, px) * mix(1.0, 0.35, smoothstep(1.0, 5.0, dist));
        grad += rainRings(p, uTime) * (1.0 - smoothstep(0.35, 1.4, dist)) * uRainRings;

        // foam textures: A and B ride on the two biggest swells so whitecaps travel with their crests, C drifts with the wind
        float th1 = dot(p, ${v2(D1x, D1z)}) * ${g5(K1)} - ${g5(W1)} * uTime + ${g5(P1)};
        float th2 = dot(p, ${v2(D2x, D2z)}) * ${g5(K2)} - ${g5(W2)} * uTime + ${g5(P2)};
        vec2 uvA = vec2(th1 / TAU * 2.0, dot(p, ${v2(-D1z, D1x)}) * ${g5((K1 / TAU) * 2)});
        vec2 uvB = vec2(th2 / TAU * 3.0, dot(p, ${v2(-D2z, D2x)}) * ${g5((K2 / TAU) * 3)});
        vec2 uvC = p * 1.3 - vec2(uTime * 4.0 / 12.0, 0.0);
        // far away the fine veins blur out in the mips, so a coarser copy of each layer takes over (offsets stay whole per loop)
        float far = smoothstep(0.0025, 0.009, px);
        vec3 fA = mix(texture2D(uFoam, uvA).rgb, texture2D(uFoam, uvA * 0.4).rgb, far);
        vec3 fB = mix(texture2D(uFoam, uvB).rgb, texture2D(uFoam, uvB / 3.0).rgb, far);
        vec3 fC = mix(texture2D(uFoam, uvC).rgb, texture2D(uFoam, p * 0.5 - vec2(uTime * 2.0 / 12.0, 0.0)).rgb, far);
        // blurred mips hold a lower average, so the vein threshold follows the pixel size on the water
        float blur = smoothstep(0.001, 0.008, px);
        float lo = mix(0.36, 0.1, blur), hi = mix(0.75, 0.34, blur);
        float vA = smoothstep(lo, hi, fA.r), vB = smoothstep(lo + 0.04, hi + 0.05, fB.r), vC = smoothstep(lo + 0.06, hi + 0.1, fC.r);
        // the foam texture also roughens the surface a little
        grad += vec2(fA.r - fA.g, fB.r - fB.b) * 0.09 * (1.0 - smoothstep(0.5, 4.0, dist));
        vec3 n = normalize(vec3(-grad.x, 1.0, -grad.y));
        if (dot(n, V) < 0.02) n = normalize(n + V * (0.02 - dot(n, V)));

        // shore: nearest island circle
        float windward = smoothstep(-0.4, 0.7, dot(sn, ${v2(-D1x, -D1z)}));
        float surge = smoothstep(-0.03, 0.08, h);
        float reach = 0.025 + 0.07 * surge * (0.4 + 0.6 * windward);
        float surf = (1.0 - smoothstep(reach * 0.45, reach, sd + 0.025 * (fC.r - 0.5))) * smoothstep(-0.07, -0.015, sd + 0.02 * (fB.r - 0.5)) * (0.6 + 0.5 * vA);
        surf = max(surf, (1.0 - smoothstep(0.0, 0.26, sd)) * smoothstep(0.3, 0.75, fB.r) * (0.45 + 0.7 * windward));
        float shallow = 1.0 - smoothstep(0.0, 0.16, sd);

        // hull: churn at the waterline, a wake behind the stern and a bow wave
        float hullFoam = (1.0 - smoothstep(0.05, 0.45, e)) * smoothstep(-0.32, -0.12, e) * (0.55 + 0.6 * smoothstep(0.25, 0.75, fB.r));
        float behind = -q.x - hl * 0.8;
        if (behind > 0.0) {
          float w = hb * 0.7 + behind * 0.36;
          float ax = (abs(q.y) - w) / (0.012 + behind * 0.05), cx = q.y / (hb * 0.55 + behind * 0.15);
          float arms = exp(-ax * ax);
          float core = exp(-cx * cx);
          float wt = texture2D(uFoam, vec2(q.x * 1.6 + uTime * 6.0 / 12.0, q.y * 1.6)).r;
          hullFoam += (arms * (0.55 + 0.5 * vC) + core * (0.45 + 0.9 * smoothstep(0.25, 0.7, wt))) * exp(-behind * 1.5);
        }
        hullFoam += smoothstep(hl * 0.2, hl * 1.05, q.x) * (1.0 - smoothstep(0.0, 0.55, e)) * smoothstep(-0.32, -0.05, e) * (0.6 + 0.4 * vA);

        float capH = smoothstep(0.055, 0.12, h);
        float foam = vA * (0.28 + 0.6 * crest) + vB * (0.18 + 0.4 * cap) + (capH * (0.1 + 0.8 * vA) + cap * (0.08 + 1.0 * vA)) * (1.0 + 2.0 * blur * (1.0 - vA)) + trail * vA * 0.8 + vC * vC * 0.14 + surf + hullFoam;
        foam = clamp(foam, 0.0, 1.0);
        float foamCov = smoothstep(0.12, 0.9, foam) * (0.55 + 0.45 * smoothstep(0.25, 0.75, fA.r * 0.7 + fB.r * 0.5));

        // lights
        vec3 toL = uLamp - vW; float dl = length(toL); vec3 Ll = toL / dl;
        vec2 bxz = normalize(uBeam.xz);
        float beam2 = pow(max(dot(normalize(-toL.xz), bxz), 0.0), 18.0) * exp(-length(toL.xz) * 0.55);
        float dF = length(uFlashPos - vW); float flashNear = uFlash / (0.5 + dF * dF);

        // water body: dark, with light scattered through thin crests and shallows
        vec3 body = mix(vec3(0.005, 0.042, 0.054), vec3(0.01, 0.085, 0.085), shallow * 0.8);
        body *= 0.6 + 0.9 * fC.g;
        body += vec3(0.006, 0.06, 0.058) * smoothstep(-0.08, 0.06, h);
        float back = pow(clamp(dot(V, -Ll), 0.0, 1.0), 3.0);
        // thin crests glow teal; the side of a wave facing the camera lets more light through
        float face = 1.0 - max(dot(n, V), 0.0);
        body += vec3(0.014, 0.17, 0.155) * crest * (0.3 + 0.25 * face + back * 2.2 / (1.0 + 2.0 * dl * dl) + 1.4 * flashNear + 2.2 * beam2) * (0.7 + 0.6 * fA.g);
        body += vec3(0.02, 0.12, 0.1) * shallow * (0.2 + flashNear);

        // reflection: the storm sky by ray, the models and clouds from the mirror target
        vec3 R = reflect(-V, n); R.y = max(abs(R.y), 0.03);
        vec3 nG = normalize(vec3(-g.y - grad.x * 0.25, 1.0, -g.z - grad.y * 0.25)); vec3 RG = reflect(-V, nG);
        vec3 refl = skyRefl(vW, normalize(R));
        if (uReflOn > 0.5) {
          vec4 rc = uReflMat * vec4(vW.x, WL, vW.z, 1.0);
          vec2 ruv = rc.xy / rc.w + grad * vec2(0.03, 0.05);
          vec4 ro = texture2D(uRefl, ruv + vec2(0.0, -0.011)) * 0.2 + texture2D(uRefl, ruv + vec2(0.0, -0.004)) * 0.3 + texture2D(uRefl, ruv + vec2(0.0, 0.004)) * 0.3 + texture2D(uRefl, ruv + vec2(0.0, 0.011)) * 0.2;
          // objects reflect less right under the lens, where the mirror image is too blurred to read
          float near = smoothstep(0.08, 0.45, dist);
          refl = refl * (1.0 - clamp(ro.a, 0.0, 1.0) * near) + ro.rgb * near;
        }
        float F = min(0.03 + 0.97 * pow(1.0 - max(dot(n, V), 0.0), 4.0), 0.8);
        vec3 water = mix(body, refl * 1.15, F);
        // glints: lighthouse lamp, stern lanterns, lightning
        float rl = max(dot(RG, Ll), 0.0);
        water += LAMP_C * (pow(rl, 260.0) * 0.45 + pow(rl, 40.0) * 0.1) * (1.0 + 2.0 * beam2);
        vec3 toS = uStern - vW; float ds = length(toS);
        float rs = max(dot(RG, toS / ds), 0.0);
        water += vec3(1.0, 0.55, 0.22) * pow(rs, 60.0) * 0.05;
        water += vec3(1.0, 0.55, 0.22) * 0.0012 / (0.004 + ds * ds) * (0.3 + crest);
        vec3 Lf = normalize(uFlashPos - vW);
        water += vec3(0.7, 0.85, 1.2) * (pow(max(dot(RG, Lf), 0.0), 140.0) * 1.2 + pow(max(dot(RG, Lf), 0.0), 12.0) * 0.08) * uFlash;

        // foam is lit like the models: storm sky, moon, lamp, beam, lightning
        float ndl = max(dot(n, MOON), 0.0);
        vec3 foamL = vec3(0.2, 0.25, 0.3) + vec3(0.36, 0.46, 0.6) * ndl + LAMP_C * (0.45 / (1.0 + 7.0 * dl * dl) + beam2 * 1.5) + vec3(0.7, 0.85, 1.2) * flashNear * 1.3;
        foamL += vec3(1.0, 0.55, 0.22) * 0.002 / (0.003 + ds * ds);
        vec3 foamC = vec3(0.85, 0.92, 0.95) * foamL * (0.75 + 0.35 * vA);
        vec3 c = mix(water, foamC, foamCov);
        // warm light from the beam on the water
        c += LAMP_C * beam2 * 0.05 * (1.0 - foamCov);
        // haze inside the storm
        c = mix(c, uFogCol * (1.0 + 2.5 * uFlash), 1.0 - exp(-uFog * uFog * dist * dist));
        if (uDbg > 0.5) c = uDbg < 1.5 ? vec3(foamCov) : uDbg < 2.5 ? vec3(vA, vB, vC) : uDbg < 3.5 ? vec3(cap, trail, capH) : foamC;
        gl_FragColor = vec4(c, 1.0);
      }`,
  }));
  scene.add(sea);

  // the body of water seen through the side of the glass
  {
    const wp = [];
    wp.push(new THREE.Vector2(0.0, -1.93), new THREE.Vector2(0.84, -1.93));
    for (let i = 0; i <= 8; i++) { const a = (i / 8) * (Math.PI / 2); wp.push(new THREE.Vector2(0.86 + 0.125 * Math.sin(a), -1.855 - 0.075 * Math.cos(a))); }
    for (let i = 0; i <= 34; i++) { const x = -1.85 + (i / 34) * 4.2; wp.push(new THREE.Vector2(profR(x) * 0.988, x)); }
    const body = new THREE.Mesh(new THREE.LatheGeometry(wp, 128).rotateZ(-Math.PI / 2), new THREE.ShaderMaterial({
      uniforms: { ...seaUniforms, uCaustics: { value: tCaustics } },
      vertexShader: `varying vec3 vW; void main(){ vW = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
      fragmentShader: /* glsl */ `${GLSL_COMMON} uniform float uTime, uFlash; uniform sampler2D uFoam, uCaustics; uniform vec3 uFlashPos, uLamp, uBeam; varying vec3 vW;
        void main(){
          float h = WL + waveH(vW.xz, uTime);
          float d = h - vW.y; if (d < 0.0) discard;
          float ph = uTime / 12.0;
          float ang = atan(vW.y, vW.z);
          vec2 q = vec2(vW.x, ang * 0.9);
          vec3 f = texture2D(uFoam, q * 0.7 + vec2(2.0 * ph, 0.0)).rgb;
          float c1 = texture2D(uCaustics, q * 0.55 + vec2(2.0 * ph, 0.2)).r, c2 = texture2D(uCaustics, q * 0.7 - vec2(0.1, 2.0 * ph)).r;
          vec3 top = vec3(0.03, 0.30, 0.31), low = vec3(0.0, 0.045, 0.07);
          vec3 col = mix(top, low, smoothstep(0.0, 0.5, d));
          col *= 0.6 + 0.8 * f.g;
          float dF = length(uFlashPos - vW); float dl = length(uLamp - vW);
          float beam = pow(max(dot(normalize((vW - uLamp).xz), normalize(uBeam.xz)), 0.0), 12.0) * exp(-dl * 0.4);
          vec3 lit = vec3(0.34, 0.42, 0.45) + vec3(0.7, 0.85, 1.25) * uFlash * 1.2 / (0.6 + dF * dF) + vec3(1.0, 0.7, 0.36) * (beam * 1.6 + 0.3 / (1.0 + 4.0 * dl * dl));
          col *= lit;
          // light shafts and caustics just under the surface
          col += vec3(0.25, 0.75, 0.68) * min(c1, c2) * 0.5 * exp(-d * 4.0) * (lit * 0.8);
          // surf line where the sea meets the glass
          float line = smoothstep(0.045, 0.0, d) * (0.55 + 0.45 * smoothstep(0.3, 0.8, f.r));
          col = mix(col, vec3(0.66, 0.78, 0.8) * lit, line);
          float bub = smoothstep(0.62, 0.9, f.r) * exp(-d * 6.0) * 0.5;
          col = mix(col, vec3(0.6, 0.75, 0.78) * lit, bub);
          gl_FragColor = vec4(col, 1.0);
        }`,
    }));
    scene.add(body);
  }

  // ---------------------------------------------------------------- clouds: soft puffs in 3D clusters under the ceiling
  const clouds = (() => {
    const R = rng(11), gauss = () => (R() + R() + R() + R() - 2) / 0.577;
    const CL = [
      // centre x, y, z, spread x, y, z, sprites, size
      [-1.45, 0.42, -0.5, 0.5, 0.1, 0.3, 34, 0.46], [-0.7, 0.5, -0.56, 0.6, 0.1, 0.26, 38, 0.48], [0.05, 0.47, -0.56, 0.55, 0.1, 0.26, 34, 0.46],
      [0.86, 0.66, -0.45, 0.55, 0.08, 0.26, 30, 0.42], [1.45, 0.46, -0.36, 0.35, 0.09, 0.3, 24, 0.38], [-1.25, 0.66, 0.06, 0.55, 0.08, 0.34, 30, 0.42],
      [-0.25, 0.72, 0.0, 0.6, 0.07, 0.34, 30, 0.42], [0.62, 0.78, 0.08, 0.5, 0.06, 0.3, 26, 0.4], [-0.6, 0.48, 0.48, 0.4, 0.05, 0.14, 14, 0.3],
      [1.15, 0.52, 0.42, 0.32, 0.05, 0.14, 12, 0.3], [-1.62, 0.6, -0.2, 0.26, 0.07, 0.24, 16, 0.36], [0.35, 0.56, -0.74, 0.45, 0.05, 0.1, 16, 0.36],
    ];
    const S = [];
    for (const [cx, cy, cz, sx, sy, sz, n, size] of CL) {
      const ph = R() * TAU, amp = 0.035 + 0.05 * R();
      for (let i = 0; i < n; i++) {
        const u = gauss() * 0.55, w = gauss() * 0.55, up = Math.abs(gauss()) * 0.7;
        let x = cx + u * sx, y = cy + up * sy, z = cz + w * sz;
        const lim = profR(x) * 0.8, r = Math.hypot(y, z);
        if (r > lim) { y *= lim / r; z *= lim / r; }
        const s = size * (0.7 + 0.55 * R()) * (1.12 - 0.3 * Math.min(Math.hypot(u, w), 1));
        S.push({ x, y, z, s, rot: (R() - 0.5) * 0.5, sheet: Math.floor(R() * 4), base: clamp(up / 1.1, 0, 1), ph, amp, bob: R() * TAU, flip: R() < 0.5 ? 1 : 0 });
      }
    }
    const N = S.length, cen = new Float32Array(N * 12), cor = new Float32Array(N * 8), pa = new Float32Array(N * 16), dr = new Float32Array(N * 16);
    const CORN = [[-1, -1], [1, -1], [1, 1], [-1, 1]];
    S.forEach((s, i) => CORN.forEach(([cx, cy], k) => {
      const j = i * 4 + k; cen.set([s.x, s.y, s.z], j * 3); cor.set([cx, cy], j * 2); pa.set([s.s, s.rot, s.sheet, s.base], j * 4); dr.set([s.ph, s.amp, s.bob, s.flip], j * 4);
    }));
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(cen, 3)); g.setAttribute('aCorner', new THREE.BufferAttribute(cor, 2));
    g.setAttribute('aP', new THREE.BufferAttribute(pa, 4)); g.setAttribute('aD', new THREE.BufferAttribute(dr, 4));
    const index = new THREE.BufferAttribute(new Uint16Array(N * 6), 1); index.setUsage(THREE.DynamicDrawUsage); g.setIndex(index);
    g.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, 0.5, 0), 3);
    const mat = new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, blending: THREE.NormalBlending,
      uniforms: { uPuffs: { value: T.puffs }, uTime: U.time, uFlash: U.flash, uFlashPos: U.flashPos, uLamp: U.lampPos, uBeam: U.beamDir, uFog: U.fog, uFogCol: U.fogCol, uInside: U.inside },
      vertexShader: /* glsl */ `
        const float TAU = 6.28318530718;
        attribute vec2 aCorner; attribute vec4 aP, aD; uniform float uTime;
        varying vec3 vW; varying vec2 vUv, vCorner; varying float vBase, vFade;
        void main(){
          vec3 c = position + vec3(aD.y * sin(TAU * uTime / 12.0 + aD.x), 0.012 * sin(TAU * 2.0 * uTime / 12.0 + aD.z), 0.018 * sin(TAU * uTime / 12.0 + aD.x * 1.7));
          float rot = aP.y + 0.07 * sin(TAU * uTime / 12.0 + aD.z);
          vec2 r2 = vec2(aCorner.x * cos(rot) - aCorner.y * sin(rot), aCorner.x * sin(rot) + aCorner.y * cos(rot));
          vec3 right = vec3(viewMatrix[0][0], viewMatrix[1][0], viewMatrix[2][0]);
          vec3 up = vec3(viewMatrix[0][1], viewMatrix[1][1], viewMatrix[2][1]);
          float sz = aP.x * (1.0 + 0.05 * sin(TAU * uTime / 12.0 + aD.z * 2.0));
          vec3 w = c + (right * r2.x + up * r2.y) * sz * 0.5;
          vW = w; vCorner = aCorner; vBase = aP.w;
          float cell = aP.z;
          vec2 o = vec2(mod(cell, 2.0), floor(cell / 2.0)) * 0.5;
          vec2 uv = aCorner * 0.5 + 0.5; if (aD.w > 0.5) uv.x = 1.0 - uv.x;
          vUv = o + uv * 0.5;
          vFade = smoothstep(0.06, 0.4, length(cameraPosition - c) - sz * 0.3);
          gl_Position = projectionMatrix * viewMatrix * vec4(w, 1.0);
        }`,
      fragmentShader: /* glsl */ `${GLSL_COMMON}
        uniform sampler2D uPuffs; uniform float uFlash, uFog, uInside; uniform vec3 uFlashPos, uLamp, uBeam, uFogCol;
        varying vec3 vW; varying vec2 vUv, vCorner; varying float vBase, vFade;
        const vec3 MOON = vec3(-0.5432, 0.7407, -0.3951);
        void main(){
          vec4 tx = texture2D(uPuffs, vUv);
          float r = length(vW.yz) / max(profR(vW.x), 1e-3);
          float a = pow(tx.a, 2.0) * 0.6 * (1.0 - smoothstep(0.83, 0.95, r)) * vFade * smoothstep(WL + 0.12, WL + 0.3, vW.y) * (0.5 + 0.5 * uInside);
          if (a < 0.004) discard;
          vec3 right = vec3(viewMatrix[0][0], viewMatrix[1][0], viewMatrix[2][0]);
          vec3 up = vec3(viewMatrix[0][1], viewMatrix[1][1], viewMatrix[2][1]);
          vec3 toC = normalize(cameraPosition - vW);
          vec2 cc = vCorner * 1.15; float zz = sqrt(max(1.0 - dot(cc, cc), 0.0));
          vec3 N = normalize(right * cc.x + up * cc.y + toC * (zz + 0.2));
          float lum = dot(tx.rgb, vec3(0.3, 0.59, 0.11));
          // dark underneath, catching a little cold light on top
          float shade = mix(0.45, 1.0, vBase) * (0.6 + 0.45 * lum);
          vec3 col = vec3(0.042, 0.055, 0.075) * shade;
          col += vec3(0.07, 0.09, 0.125) * max(dot(N, MOON) * 0.6 + 0.4, 0.0) * (0.5 + 0.5 * lum) * (0.3 + 0.7 * vBase);
          col += vec3(0.0, 0.025, 0.03) * max(-N.y, 0.0);
          // lightning lights the clouds from inside, strongest at the thin edges
          float df = length(vW - uFlashPos);
          float fl = uFlash / (0.08 + df * df) * (0.35 + 0.65 * uInside);
          col += vec3(0.55, 0.68, 1.0) * fl * (0.25 + 0.75 * lum) * (0.55 + 0.6 * (1.0 - tx.a)) * 0.7;
          // the lighthouse beam and lamp warm what they pass
          vec3 toP = vW - uLamp; float along = dot(toP, uBeam); float pd = length(toP - uBeam * along);
          float al = max(along, 0.0), cq = pd / (0.03 + al * 0.14);
          float cone = step(0.0, along) * (exp(-cq * cq) + 0.25 * exp(-pd / (0.04 + al * 0.18))) * exp(-al * 0.45);
          float dl = length(toP);
          col += vec3(1.0, 0.64, 0.3) * (cone * 0.55 + 0.25 / (1.0 + 25.0 * dl * dl)) * (0.35 + 0.65 * lum);
          float dist = length(cameraPosition - vW);
          col = mix(col, uFogCol * (1.0 + 2.0 * uFlash), 1.0 - exp(-uFog * uFog * dist * dist));
          gl_FragColor = vec4(col, a);
        }`,
    });
    const mesh = new THREE.Mesh(g, mat); mesh.frustumCulled = false; mesh.renderOrder = 2; mesh.layers.enable(REFL); mesh.visible = params.get("clouds") !== "0"; scene.add(mesh);
    const depth = new Float32Array(N), order = Array.from({ length: N }, (_, i) => i), fwd = new THREE.Vector3();
    return {
      mesh,
      sort(t, cam) {
        cam.getWorldDirection(fwd); const cp = cam.position;
        for (let i = 0; i < N; i++) { const s = S[i]; depth[i] = (s.x + s.amp * Math.sin((TAU * t) / LOOP + s.ph) - cp.x) * fwd.x + (s.y - cp.y) * fwd.y + (s.z - cp.z) * fwd.z; }
        order.sort((a, b) => depth[b] - depth[a]);
        const ix = index.array;
        for (let k = 0; k < N; k++) { const b = order[k] * 4, o = k * 6; ix[o] = b; ix[o + 1] = b + 1; ix[o + 2] = b + 2; ix[o + 3] = b; ix[o + 4] = b + 2; ix[o + 5] = b + 3; }
        index.needsUpdate = true;
      },
    };
  })();

  // lightning bolts (three in one Nano Banana 3 sheet). Their tops fade into the cloud base.
  const FLASHES = [
    { t: 11.99, pos: [-0.3, -0.5], bolt: 1, gain: 1.0 }, { t: 2.15, pos: [-1.45, -0.5], bolt: 0, gain: 0.8 }, { t: 4.48, pos: [-0.55, -0.45], bolt: 2, gain: 0.9 },
    { t: 6.3, pos: [0.15, -0.6], bolt: 0, gain: 0.9 }, { t: 7.85, pos: [1.3, -0.35], bolt: 1, gain: 0.9 }, { t: 10.5, pos: [-1.0, -0.5], bolt: 2, gain: 0.85 },
  ];
  const bolts = FLASHES.map((f) => {
    const b = card(tLightning, 0.62, 0.62 / 1.22, new THREE.Vector3(f.pos[0], WL - 0.06, f.pos[1]), { additive: true, clip: true, u0: f.bolt / 3 + 0.01, u1: (f.bolt + 1) / 3 - 0.01, gain: 2.4, order: 4, top: 0.5 });
    b.visible = false; b.layers.enable(REFL); return b;
  });
  const flashEnv = (dt) => (dt < 0 || dt > 0.7 ? 0 : Math.max(0, Math.exp(-6.5 * dt) * (0.6 + 0.4 * Math.cos(dt * 34)) + (dt > 0.2 ? 0.55 * Math.exp(-11 * (dt - 0.2)) : 0)));

  // lighthouse lamp and beam
  const glow = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, ...ADD, uniforms: { uPower: { value: 1 } },
    vertexShader: `varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
    fragmentShader: `uniform float uPower; varying vec2 vUv; void main(){ float d = length(vUv - 0.5) * 2.0; float g = exp(-d * d * 9.0) * 1.2 + exp(-d * 34.0) * 3.0 + pow(max(1.0 - d, 0.0), 3.0) * 0.12; gl_FragColor = vec4(vec3(1.0, 0.74, 0.40) * g * uPower, 1.0); }`,
  }));
  glow.renderOrder = 8; glow.layers.enable(REFL); scene.add(glow);

  const BEAM_LEN = 2.7;
  const beamGeo = new THREE.CylinderGeometry(0.34, 0.012, BEAM_LEN, 48, 24, true).rotateZ(-Math.PI / 2).translate(BEAM_LEN / 2, 0, 0);
  const beam = new THREE.Mesh(beamGeo, new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, side: THREE.DoubleSide, ...ADD, uniforms: { uRain: { value: tRain }, uTime: U.time, uLen: { value: BEAM_LEN }, uPower: { value: 1 } },
    vertexShader: `varying vec3 vL, vN, vV; void main(){ vL = position; vec4 mv = modelViewMatrix * vec4(position, 1.0); vN = normalize(normalMatrix * normal); vV = normalize(-mv.xyz); gl_Position = projectionMatrix * mv; }`,
    fragmentShader: /* glsl */ `uniform sampler2D uRain; uniform float uTime, uLen, uPower; varying vec3 vL, vN, vV;
      void main(){
        float along = vL.x / uLen;
        float facing = abs(dot(normalize(vN), normalize(vV)));
        float body = pow(facing, 2.4);
        float fall = pow(clamp(1.0 - along, 0.0, 1.0), 1.35) * smoothstep(0.0, 0.03, along);
        float ang = atan(vL.y, vL.z);
        float streak = texture2D(uRain, vec2(ang * 0.4, along * 1.2 - uTime * 4.0 / 12.0)).r;
        float i = body * fall * (0.5 + 1.4 * streak);
        gl_FragColor = vec4(vec3(1.0, 0.66, 0.30) * i * 0.42 * uPower, 1.0);
      }`,
  }));
  const beamPivot = new THREE.Group(); beamPivot.add(beam); beam.renderOrder = 7; beam.layers.enable(REFL); scene.add(beamPivot);

  // ---------------------------------------------------------------- spray: bursts where the swell hits the rocks and the bow, timed to the crests
  const islandC = new THREE.Vector2(ISLE0.x, ISLE0.z);
  const emitters = [];
  {
    // windward points on the shore circles, facing the incoming swell
    const cand = [];
    for (const s of shore) if (s.w > 0.5) for (const a of [-0.7, 0, 0.7]) {
      const ang = Math.atan2(-D1z, -D1x) + a, x = s.x + Math.cos(ang) * s.z * 0.95, z = s.y + Math.sin(ang) * s.z * 0.95;
      const out = new THREE.Vector2(x, z).sub(islandC); const score = out.normalize().dot(new THREE.Vector2(-D1x, -D1z));
      cand.push({ x, z, score, out });
    }
    cand.sort((a, b) => b.score - a.score);
    for (const c of cand.slice(0, 5)) emitters.push({ pos: new THREE.Vector3(c.x, WL, c.z), out: c.out, bow: false, o: crestPhase(c.x, c.z), size: 0.3 + 0.08 * Math.random() });
    const bx = SHIP0.x + Math.cos(SHIP_YAW) * (HULL.cx + SHIP_L * 0.5), bz = SHIP0.z - Math.sin(SHIP_YAW) * (HULL.cx + SHIP_L * 0.5);
    emitters.push({ pos: new THREE.Vector3(bx, WL, bz), out: new THREE.Vector2(Math.cos(SHIP_YAW), -Math.sin(SHIP_YAW)), bow: true, o: crestPhase(bx, bz), size: 0.24 });
  }
  const uBow = { value: new THREE.Vector3() };
  const sprayCards = emitters.map((em) => {
    const m = card(tSpray, em.size, 1, em.pos.clone().setY(WL - 0.03), { additive: true, gain: 0.8, order: 6, clip: true });
    m.userData.em = em; return m;
  });
  const sprayPts = (() => {
    const R = rng(5), PER = 260, N = emitters.length * PER;
    const aE = new Float32Array(N * 4), aV = new Float32Array(N * 4), aS = new Float32Array(N * 4);
    emitters.forEach((em, ei) => {
      for (let k = 0; k < PER; k++) {
        const i = ei * PER + k, mist = R() < 0.22;
        const spreadA = (R() - 0.5) * 2.2, sp = (mist ? 0.15 : 0.28) + 0.4 * R();
        const ox = em.out.x * Math.cos(spreadA) - em.out.y * Math.sin(spreadA), oz = em.out.x * Math.sin(spreadA) + em.out.y * Math.cos(spreadA);
        const up = (em.bow ? 0.3 : 0.4) + 0.35 * R();
        const jx = (R() - 0.5) * 0.08, jz = (R() - 0.5) * 0.08;
        aE.set([em.pos.x + jx, WL + 0.0, em.pos.z + jz, em.bow ? 1 : 0], i * 4);
        aV.set([ox * sp * (em.bow ? 0.7 : 0.45), up * (mist ? 0.6 : 1.0), oz * sp * (em.bow ? 0.7 : 0.45), R() * 0.22], i * 4);
        aS.set([mist ? 0.03 + 0.05 * R() : 0.0018 + 0.0035 * R(), mist ? 1 : 0, em.o, R()], i * 4);
      }
    });
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(aE.slice(0, N * 3).fill(0), 3));
    g.setAttribute('aE', new THREE.BufferAttribute(aE, 4)); g.setAttribute('aV', new THREE.BufferAttribute(aV, 4)); g.setAttribute('aS', new THREE.BufferAttribute(aS, 4));
    const mat = new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, blending: THREE.NormalBlending,
      uniforms: { uTime: U.time, uBow: uBow, uProj: { value: 1 }, uFlash: U.flash, uFlashPos: U.flashPos, uLamp: U.lampPos, uBeam: U.beamDir, uFog: U.fog, uFogCol: U.fogCol },
      vertexShader: /* glsl */ `${GLSL_COMMON}
        attribute vec4 aE, aV, aS; uniform float uTime, uProj; uniform vec3 uBow; varying float vA, vMist; varying vec3 vW;
        void main(){
          vec3 e = aE.w > 0.5 ? uBow : aE.xyz;
          float ph = fract(uTime * 5.0 / 12.0 + aS.z);
          float tau = ph * 2.4 - aV.w;
          float life = aS.y > 0.5 ? 1.3 : 0.85;
          vec3 P = e + aV.xyz * tau + vec3(0.28, aS.y > 0.5 ? -0.3 : -1.6, 0.02) * 0.5 * tau * tau;
          float k = tau / life;
          float alive = step(0.0, tau) * (1.0 - smoothstep(0.55, 1.0, k)) * smoothstep(0.0, 0.06, tau);
          alive *= smoothstep(-0.004, 0.012, P.y - (WL + waveH(P.xz, uTime)));
          float r = length(P.yz) / max(profR(P.x), 1e-3); alive *= 1.0 - smoothstep(0.86, 0.95, r);
          vA = alive * (aS.y > 0.5 ? 0.16 : 0.75) * (0.5 + 0.5 * aS.w);
          vMist = aS.y; vW = P;
          vec4 mv = viewMatrix * vec4(P, 1.0);
          gl_PointSize = alive > 0.001 ? clamp(aS.x * (1.0 + 1.2 * k * aS.y) * uProj / max(-mv.z, 0.01), 1.5, aS.y > 0.5 ? 160.0 : 14.0) : 0.0;
          gl_Position = projectionMatrix * mv;
        }`,
      fragmentShader: /* glsl */ `uniform float uFlash, uFog; uniform vec3 uFlashPos, uLamp, uBeam, uFogCol; varying float vA, vMist; varying vec3 vW;
        void main(){
          float d = length(gl_PointCoord - 0.5) * 2.0;
          float m = vMist > 0.5 ? exp(-d * d * 3.0) * (1.0 - d) : smoothstep(1.0, 0.4, d);
          if (m * vA < 0.003) discard;
          float dF = length(uFlashPos - vW), dl = length(uLamp - vW);
          vec3 toP = vW - uLamp; float along = dot(toP, uBeam); float pd = length(toP - uBeam * along);
          float al = max(along, 0.0), cq = pd / (0.03 + al * 0.15);
          float cone = step(0.0, along) * exp(-cq * cq) * exp(-al * 0.4);
          vec3 c = vec3(0.40, 0.48, 0.52) * 0.6 + vec3(0.7, 0.85, 1.2) * uFlash * 1.5 / (0.5 + dF * dF) + vec3(1.0, 0.68, 0.34) * (0.5 / (1.0 + 8.0 * dl * dl) + cone * 1.5);
          float dist = length(cameraPosition - vW);
          c = mix(c, uFogCol, 1.0 - exp(-uFog * uFog * dist * dist));
          gl_FragColor = vec4(c, m * vA);
        }`,
    });
    const pts = new THREE.Points(g, mat); pts.frustumCulled = false; pts.renderOrder = 5; scene.add(pts); return pts;
  })();

  // ---------------------------------------------------------------- rain: streaks that fall through the whole bottle, plus sheets that travel with the camera inside
  const rain = (() => {
    const R = rng(3), N = 7000;
    const aR = new Float32Array(N * 16), aC = new Float32Array(N * 8), aL = new Float32Array(N * 8), idx = new Uint32Array(N * 6);
    const SP = [18, 21, 24, 27];
    for (let i = 0; i < N; i++) {
      const x = -2.15 + 3.9 * R(), z = (R() * 2 - 1) * 0.92, o = R(), n = SP[Math.floor(R() * SP.length)];
      const len = 0.04 + 0.05 * R(), br = 0.5 + 0.5 * R();
      for (let k = 0; k < 4; k++) { const j = i * 4 + k; aR.set([x, z, o, n], j * 4); aC.set([k & 1 ? 1 : -1, k < 2 ? 0 : 1], j * 2); aL.set([len, br], j * 2); }
      idx.set([i * 4, i * 4 + 1, i * 4 + 3, i * 4, i * 4 + 3, i * 4 + 2], i * 6);
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(N * 12), 3));
    g.setAttribute('aR', new THREE.BufferAttribute(aR, 4)); g.setAttribute('aC', new THREE.BufferAttribute(aC, 2)); g.setAttribute('aL', new THREE.BufferAttribute(aL, 2));
    g.setIndex(new THREE.BufferAttribute(idx, 1));
    const mat = new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, ...ADD,
      uniforms: { uTime: U.time, uPx: { value: 0.001 }, uFlash: U.flash, uFlashPos: U.flashPos, uLamp: U.lampPos, uBeam: U.beamDir, uInside: U.inside },
      vertexShader: /* glsl */ `${GLSL_COMMON}
        attribute vec4 aR; attribute vec2 aC, aL; uniform float uTime, uPx; varying float vA, vSide, vEnd; varying vec3 vW;
        void main(){
          float f = fract(uTime * aR.w / 12.0 + aR.z);
          float y = 0.95 - f * 1.45;
          vec3 dir = normalize(vec3(0.2, -1.0, 0.05));
          vec3 head = vec3(aR.x + 0.2 * (0.95 - y), y, aR.y + 0.05 * (0.95 - y));
          vec3 P = head - dir * aL.x * aC.y;
          vec3 toC = cameraPosition - P;
          vec3 side = normalize(cross(dir, toC));
          float depth = max(-(viewMatrix * vec4(P, 1.0)).z, 0.001);
          float w = max(0.0016, uPx * depth * 1.4);
          P += side * aC.x * w * 0.5;
          float r = length(head.yz) / max(profR(head.x), 1e-3);
          float wet = head.y - (WL + waveH(head.xz, uTime));
          vA = aL.y * min(1.0, 0.0016 / w) * (1.0 - smoothstep(0.85, 0.94, r)) * smoothstep(-0.01, 0.02, wet) * smoothstep(0.04, 0.15, depth);
          vSide = aC.x; vEnd = aC.y; vW = P;
          gl_Position = projectionMatrix * viewMatrix * vec4(P, 1.0);
        }`,
      fragmentShader: /* glsl */ `uniform float uFlash, uInside; uniform vec3 uFlashPos, uLamp, uBeam; varying float vA, vSide, vEnd; varying vec3 vW;
        void main(){
          float a = vA * (1.0 - vSide * vSide) * (0.25 + 0.75 * (1.0 - vEnd));
          if (a < 0.002) discard;
          vec3 toP = vW - uLamp; float along = dot(toP, uBeam); float pd = length(toP - uBeam * along);
          float al = max(along, 0.0), cq = pd / (0.025 + al * 0.13);
          float cone = step(0.0, along) * exp(-cq * cq) * exp(-al * 0.35);
          float dF = length(uFlashPos - vW), dl = length(toP);
          vec3 c = vec3(0.45, 0.55, 0.65) * (0.22 + 1.8 * uFlash / (0.4 + dF * dF)) + vec3(1.0, 0.7, 0.36) * (cone * 1.8 + 0.4 / (1.0 + 30.0 * dl * dl));
          gl_FragColor = vec4(c * a * (0.75 + 0.25 * uInside), 1.0);
        }`,
    });
    const m = new THREE.Mesh(g, mat); m.frustumCulled = false; m.renderOrder = 9; scene.add(m); return m;
  })();
  const rainMat = (scale, speed, gain) => new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, side: THREE.DoubleSide, ...ADD,
    uniforms: { uRain: { value: tRain }, uTime: U.time, uFlash: U.flash, uScale: { value: scale }, uSpeed: { value: speed }, uGain: { value: gain }, uInside: U.inside, uLamp: U.lampPos, uBeam: U.beamDir },
    vertexShader: `varying vec2 vUv; varying vec3 vW; void main(){ vUv = uv; vec4 w = modelMatrix * vec4(position, 1.0); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }`,
    fragmentShader: /* glsl */ `${GLSL_COMMON} uniform sampler2D uRain; uniform float uTime, uFlash, uScale, uSpeed, uGain, uInside; uniform vec3 uLamp, uBeam; varying vec2 vUv; varying vec3 vW;
      void main(){
        float r = length(vW.yz) / max(profR(vW.x), 1e-3);
        float m = (1.0 - smoothstep(0.80, 0.94, r)) * smoothstep(-0.03, 0.06, vW.y - WL);
        if (m < 0.002 || uInside < 0.01) discard;
        vec2 uv = vUv * uScale;
        uv.x += uv.y * 0.22;
        uv.y += uTime * uSpeed / 12.0;
        float s = texture2D(uRain, uv).r;
        vec3 toP = vW - uLamp; float beam = pow(max(dot(normalize(toP), normalize(uBeam)), 0.0), 30.0) * exp(-length(toP) * 0.6);
        vec3 c = vec3(0.55, 0.66, 0.74) * (0.5 + 2.2 * uFlash) + vec3(1.0, 0.75, 0.42) * beam * 5.0;
        gl_FragColor = vec4(c * s * m * uGain * uInside, 1.0);
      }`,
  });
  [[0.16, 2.2, 26, 0.16], [0.4, 3.4, 34, 0.16]].forEach(([d, sc, sp, g]) => {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(d * 4.2, d * 2.4), rainMat(sc, sp, g)); m.position.z = -d; m.renderOrder = 10; camera.add(m);
  });

  // ---------------------------------------------------------------- post
  const rt = new THREE.WebGLRenderTarget(W, H, { type: THREE.HalfFloatType, samples: 4 });
  const composer = new EffectComposer(renderer, rt);
  composer.setPixelRatio(1); composer.setSize(W, H);
  composer.addPass(new RenderPass(scene, camera));
  if (OPT.refract) composer.addPass(new GlassPass(glassScene, camera, glassFrontMat.uniforms));
  composer.addPass(new ShaderPass({
    uniforms: { tDiffuse: { value: null } },
    vertexShader: `varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
    fragmentShader: `uniform sampler2D tDiffuse; varying vec2 vUv; void main(){ vec3 c = texture2D(tDiffuse, vUv).rgb; if (!(c.r >= 0.0) || !(c.g >= 0.0) || !(c.b >= 0.0)) c = vec3(0.0); gl_FragColor = vec4(min(c, vec3(40.0)), 1.0); }`,
  }));
  const bloom = new UnrealBloomPass(new THREE.Vector2(W, H), 0.62, 0.7, 0.78);
  composer.addPass(bloom);
  const grade = new ShaderPass({
    uniforms: { tDiffuse: { value: null }, uWhite: { value: 0 }, uRipple: { value: 0 }, uVig: { value: 1 } },
    vertexShader: `varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
    fragmentShader: /* glsl */ `uniform sampler2D tDiffuse; uniform float uWhite, uRipple, uVig; varying vec2 vUv;
      void main(){
        vec2 c = vUv - 0.5; float r = length(c * vec2(1.78, 1.0));
        // a ring of refraction as the lens passes through the glass
        vec2 uv = vUv + normalize(c + 1e-5) * sin(r * 26.0 - uRipple * 9.0) * 0.012 * uRipple * smoothstep(0.0, 0.5, r);
        float ab = 0.0012 + 0.006 * uRipple;
        vec3 col = vec3(texture2D(tDiffuse, uv + c * ab).r, texture2D(tDiffuse, uv).g, texture2D(tDiffuse, uv - c * ab).b);
        col *= mix(1.0, smoothstep(1.25, 0.35, r), 0.62 * uVig);
        col = mix(col, col * vec3(0.96, 1.0, 1.05), 0.5);
        col += vec3(1.0, 0.93, 0.82) * uWhite;
        gl_FragColor = vec4(col, 1.0);
      }`,
  });
  composer.addPass(grade);
  composer.addPass(new OutputPass());

  // ---------------------------------------------------------------- camera path
  const T0 = new THREE.Vector3(0.62, -0.1, 0);
  const orbit = (aDeg, eDeg, r) => { const a = rad(aDeg), e = rad(eDeg); return new THREE.Vector3(T0.x - Math.sin(a) * Math.cos(e) * r, T0.y + Math.sin(e) * r, T0.z + Math.cos(a) * Math.cos(e) * r); };
  const HERO = orbit(27, 10, 7.0);
  const V3 = (x, y, z) => new THREE.Vector3(x, y, z);
  // hold, cursor orbit, dive through the glass, along the ship, across to the harbour, slow through the town, rise past the lamp, back out
  const posKeys = [
    [0.0, HERO, true], [0.5, HERO, true], [1.5, orbit(46, 14, 6.9)], [2.6, orbit(5, 8, 6.4)], [3.3, V3(-0.55, 0.55, 3.7)], [3.9, V3(-1.05, 0.2, 1.03)],
    [4.5, V3(-1.30, -0.02, 0.48)], [5.3, V3(-0.62, -0.06, 0.42)], [6.2, V3(0.20, -0.08, 0.62)], [7.1, V3(0.92, -0.10, 0.66)], [8.0, V3(1.24, -0.13, 0.43)],
    [8.8, V3(1.14, 0.08, 0.36)], [9.7, V3(0.72, 0.52, 0.72)], [10.4, V3(0.0, 0.80, 1.45)], [12.0, HERO, true],
  ];
  const tgtKeys = [
    [0.0, T0, true], [0.5, T0, true], [2.6, T0], [3.3, V3(-0.6, 0.0, 0)], [3.9, V3(-0.95, 0.03, -0.05)], [4.6, V3(-0.85, 0.03, -0.05)], [5.4, V3(-0.2, 0.12, -0.1)],
    [6.2, V3(0.45, 0.10, -0.35)], [7.1, V3(1.0, -0.08, 0.05)], [8.0, V3(1.08, -0.10, 0.0)], [8.8, V3(0.78, 0.02, -0.15)], [9.7, V3(0.45, 0.35, -0.3)],
    [10.4, V3(0.55, 0.1, -0.1)], [12.0, T0, true],
  ];
  const fovKeys = [[0.0, 30, true], [0.5, 30, true], [2.6, 30, true], [3.3, 37], [3.9, 54], [4.5, 62], [8.0, 58], [9.7, 56], [10.4, 42], [12.0, 30, true]];
  function hermite(keys, t, out) {
    const n = keys.length; let i = 0; while (i < n - 2 && t > keys[i + 1][0]) i++;
    const isV = keys[0][1].isVector3;
    const val = (k) => keys[k][1];
    const tan = (k) => {
      if (keys[k][2] || k === 0 || k === n - 1) return isV ? new THREE.Vector3() : 0;
      const dt = keys[k + 1][0] - keys[k - 1][0];
      return isV ? val(k + 1).clone().sub(val(k - 1)).divideScalar(dt) : (val(k + 1) - val(k - 1)) / dt;
    };
    const h = keys[i + 1][0] - keys[i][0], s = clamp((t - keys[i][0]) / h, 0, 1), s2 = s * s, s3 = s2 * s;
    const a = 2 * s3 - 3 * s2 + 1, b = s3 - 2 * s2 + s, c = -2 * s3 + 3 * s2, d = s3 - s2;
    if (!isV) return a * val(i) + b * h * tan(i) + c * val(i + 1) + d * h * tan(i + 1);
    return out.set(0, 0, 0).addScaledVector(val(i), a).addScaledVector(tan(i), b * h).addScaledVector(val(i + 1), c).addScaledVector(tan(i + 1), d * h);
  }

  // cursor: appears, grabs the bottle, drags left then right, lets go
  const azKeys = [[0.0, 27, true], [0.5, 27, true], [1.5, 46], [2.6, 5], [3.0, 0, true]];
  function cursorAt(t) {
    const show = smooth(0.15, 0.4, t) * (1 - smooth(2.7, 3.0, t));
    const az = hermite(azKeys, Math.min(t, 3.0));
    const inT = smooth(0.15, 0.52, t);
    let x = 1000 - (az - 27) * 13, y = 560 + Math.sin(clamp((t - 0.5) / 2.1, 0, 1) * Math.PI) * -26;
    x = THREE.MathUtils.lerp(1380, x, inT); y = THREE.MathUtils.lerp(900, y, inT);
    const down = t > 0.48 && t < 2.65;
    return { x, y, show, scale: down ? 0.86 : 1 };
  }
  // the moments the lens passes through the glass, found from the path itself
  const crossT = [];
  { const q = new THREE.Vector3(); let prev = null;
    for (let i = 0; i <= 1200; i++) { hermite(posKeys, i / 100, q); const ins = Math.hypot(q.y, q.z) / Math.max(profR(q.x), 1e-3) < 0.96; if (prev !== null && ins !== prev) crossT.push(i / 100); prev = ins; } }

  // ---------------------------------------------------------------- ship on the swell
  const _p = new THREE.Vector3();
  const sternW = new THREE.Vector3(), bowW = new THREE.Vector3();
  function placeShip(t) {
    const yaw = SHIP_YAW + 0.06 * Math.sin((TAU * t) / LOOP + 0.6);
    const cx = SHIP0.x + 0.05 * Math.sin((TAU * t) / LOOP), cz = SHIP0.z + 0.02 * Math.sin((TAU * t) / LOOP + 1.2);
    const fx = Math.cos(yaw), fz = -Math.sin(yaw), lx = -fz, lz = fx;   // bow and port directions
    const a = SHIP_L * 0.4, b = SHIP_B * 0.5;
    const hc = waveH(cx, cz, t);
    const hB = waveH(cx + fx * a, cz + fz * a, t), hS = waveH(cx - fx * a, cz - fz * a, t);
    const hP = waveH(cx + lx * b, cz + lz * b, t), hR = waveH(cx - lx * b, cz - lz * b, t);
    const heave = (2 * hc + hB + hS + hP + hR) / 6;
    const pitch = clamp(Math.atan2(hB - hS, 2 * a) * 0.9 + 0.02 * Math.sin((TAU * 3 * t) / LOOP + 0.4), -0.3, 0.3);
    const roll = clamp(-Math.atan2(hP - hR, 2 * b) * 0.35 + 0.05 * Math.sin((TAU * 2 * t) / LOOP + 1.1) + 0.035 * Math.sin((TAU * 3 * t) / LOOP + 2.0) - 0.04, -0.28, 0.28);
    ship.group.position.set(cx, WL + heave * 0.92 - 0.004, cz);
    ship.group.rotation.set(roll, yaw, pitch, 'YZX');
    ship.group.updateMatrixWorld(true);
    seaUniforms.uShipPos.value.copy(ship.group.localToWorld(_p.set(HULL.cx, 0, 0)));
    seaUniforms.uShipDir.value.set(fx, fz);
    sternW.copy(ship.group.localToWorld(_p.set(HULL.sternX - 0.01, 0.13, 0)));
    seaUniforms.uStern.value.copy(sternW);
    bowW.copy(ship.group.localToWorld(_p.set(HULL.cx + SHIP_L * 0.5, 0, 0))); bowW.y = WL + waveH(bowW.x, bowW.z, t);
    uBow.value.copy(bowW);
  }

  // ---------------------------------------------------------------- frame
  const tgt = new THREE.Vector3(), camPos = new THREE.Vector3(), tmp = new THREE.Vector3();
  const flashPos = new THREE.Vector3(), centre = new THREE.Vector3(0, -0.1, -0.1);
  function frame(tRaw) {
    const t = wrapT(tRaw);
    U.time.value = t;

    // camera
    let fov;
    if (OPT.cam) { camPos.set(OPT.cam[0], OPT.cam[1], OPT.cam[2]); tgt.set(OPT.cam[3], OPT.cam[4], OPT.cam[5]); fov = OPT.cam[6] || 50; }
    else { hermite(posKeys, t, camPos); hermite(tgtKeys, t, tgt); fov = hermite(fovKeys, t); }
    const rIn = Math.hypot(camPos.y, camPos.z) / Math.max(profR(camPos.x), 1e-3);
    const inside = 1 - smooth(0.9, 1.02, rIn);
    if (inside > 0.5 && !OPT.cam) camPos.y = Math.max(camPos.y, WL + waveH(camPos.x, camPos.z, t) + 0.075);
    U.inside.value = inside;
    camera.position.copy(camPos); camera.fov = fov; camera.near = 0.012 + 0.2 * (1 - inside) * smooth(1.2, 3, camPos.length()); camera.updateProjectionMatrix();
    camera.lookAt(tgt);
    // a little bank and shake on the sea
    if (!OPT.cam) {
      const shake = inside * 0.012;
      camera.rotateZ(inside * (0.05 * Math.sin((TAU * 2 * t) / LOOP + 1.0)) + shake * Math.sin((TAU * 23 * t) / LOOP));
      camera.rotateX(shake * 0.6 * Math.sin((TAU * 17 * t) / LOOP + 2.0));
    }
    camera.updateMatrixWorld(true);
    const pxK = (2 * Math.tan(rad(camera.fov) / 2)) / H;
    rain.material.uniforms.uPx.value = pxK;
    sprayPts.material.uniforms.uProj.value = 1 / pxK;
    U.fog.value = 0.42 * inside;
    scene.fog.density = 0.42 * inside;
    seaUniforms.uRainRings.value = inside;

    // cards face the camera around the vertical axis
    for (const c of cards) if (c.userData.billboard) c.rotation.y = Math.atan2(camPos.x - c.position.x, camPos.z - c.position.z);

    // the models
    placeShip(t);
    safeUpdate(ship, t); safeUpdate(island, t);
    island.group.updateMatrixWorld(true);

    // lighthouse lamp and beam: three turns per loop, tipped slightly down
    const lamp = U.lampPos.value.copy(lampLocal); island.group.localToWorld(lamp);
    const ba = rad(16) + (TAU * 4 * t) / LOOP;
    U.beamDir.value.set(Math.cos(ba), -0.07, Math.sin(ba)).normalize();
    beamPivot.position.copy(lamp); beamPivot.rotation.set(0, -ba, 0); beamPivot.rotateZ(-0.07);
    tmp.copy(camPos).sub(lamp); const dCam = tmp.length(); tmp.normalize();
    const flare = Math.pow(Math.max(tmp.dot(U.beamDir.value), 0), 90);
    glow.position.copy(lamp).addScaledVector(tmp, 0.03); glow.quaternion.copy(camera.quaternion);
    const gs = (0.16 + 0.5 * flare) * (0.6 + 0.25 * dCam); glow.scale.set(gs, gs, gs);
    glow.material.uniforms.uPower.value = 1.5 + 7 * flare;
    beam.material.uniforms.uPower.value = 1 + 2.5 * flare;

    // lightning
    let fl = 0, fi = -1;
    FLASHES.forEach((f, i) => { const e = flashEnv(wrapT(t - f.t)) * f.gain; bolts[i].visible = e > 0.02; bolts[i].material.uniforms.uOpacity.value = Math.min(1, e * 1.15); if (e > fl) { fl = e; fi = i; } });
    U.flash.value = fl;
    if (fi >= 0) U.flashPos.value.set(FLASHES[fi].pos[0], 0.5, FLASHES[fi].pos[1]);
    flashPos.copy(U.flashPos.value);
    rig.set({ lampPos: lamp, beamDir: U.beamDir.value, flash: fl, flashPos, centre });

    // spray bursts, timed to the crests at each emitter
    for (const s of sprayCards) {
      const em = s.userData.em, ph = fract((t * 5) / LOOP + em.o);
      if (em.bow) s.position.set(bowW.x, bowW.y - 0.03, bowW.z);
      const k = 0.45 + 0.75 * Math.sqrt(ph); s.scale.set(k, k * (0.7 + 0.5 * ph), k);
      s.material.uniforms.uOpacity.value = Math.sin(Math.PI * Math.pow(ph, 0.6)) * (1 - ph) * 1.3 * (0.5 + 0.5 * (1 + fl));
    }

    clouds.sort(t, camera);

    // lens events: whiteout as the beam sweeps across the lens, ripple through the glass
    const cross = OPT.cam ? 0 : crossT.reduce((a, c) => a + Math.exp(-Math.pow((t - c) / 0.16, 2)), 0);
    grade.uniforms.uWhite.value = inside * flare * flare * 0.55 + cross * 0.05;
    grade.uniforms.uRipple.value = cross;
    grade.uniforms.uVig.value = 1 - 0.4 * inside;
    bloom.strength = 0.62 + 0.25 * inside;

    // cursor
    const cu = cursorAt(t);
    cursorEl.style.opacity = OPT.cam ? '0' : cu.show.toFixed(3);
    cursorEl.style.transform = `translate(${cu.x.toFixed(1)}px, ${cu.y.toFixed(1)}px) scale(${cu.scale})`;

    // shadows once per frame, then the mirror view of the sea, then the film
    renderer.shadowMap.needsUpdate = true;
    seaUniforms.uReflOn.value = renderReflection() ? 1 : 0;
    window.__cross = crossT; window.__dbg = { pos: camPos.toArray(), inside, flare, fov: camera.fov, ship: ship.real ? 'model' : 'stand-in', island: island.real ? 'model' : 'stand-in', lamp: lamp.toArray().map((v) => +v.toFixed(3)), hull: Object.fromEntries(Object.entries(HULL).map(([k, v]) => [k, +v.toFixed(3)])) };
    composer.render();
  }

  window.renderAt = frame;
  window.__ready = true;
  if (params.has('t')) frame(parseFloat(params.get('t')));
  else { const t0 = performance.now(); const loop = () => { frame((performance.now() - t0) / 1000); requestAnimationFrame(loop); }; loop(); }
}

build().catch((e) => { console.error(e); window.__error = String(e && e.stack || e); });
