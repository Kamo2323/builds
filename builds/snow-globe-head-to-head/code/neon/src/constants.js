import * as THREE from 'three';

export const FPS = 30;
export const DURATION = 30.0;
export const TOTAL_FRAMES = 900;

// World & Globe coordinate system
// Desk surface sits at world y = 0.0
// Globe group rests at world (0, GLOBE_REST_Y, 0)
export const GLOBE_RADIUS = 10.0;
export const GLOBE_REST_Y = 7.2;
export const GROUND_Y = -2.4;       // City ground inside globeGroup local coords
export const CANAL_ICE_Y = -2.62;   // Sunken frozen canal surface inside globeGroup local coords
export const CANAL_WIDTH = 2.55;
export const CITY_MAX_R = 9.2;

// Deterministic PRNG (Mulberry32)
export function createRng(seed = 20261218) {
  let a = seed >>> 0;
  return function rng() {
    a |= 0;
    a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export function clamp(v, lo, hi) {
  return Math.max(lo, Math.min(hi, v));
}

export function lerp(a, b, t) {
  return a + (b - a) * t;
}

export function smoothstep(edge0, edge1, x) {
  const t = clamp((x - edge0) / (edge1 - edge0), 0, 1);
  return t * t * (3 - 2 * t);
}

export function smootherstep(edge0, edge1, x) {
  const t = clamp((x - edge0) / (edge1 - edge0), 0, 1);
  return t * t * t * (t * (t * 6 - 15) + 10);
}

// Master Tram Closed Loop in globeGroup local XZ coordinates
// Passes gracefully down the Entry Boulevard (x ~ -0.35, z = 2.0..5.8),
// sweeps around the West/South side of the lit Square, and returns along the West Avenue.
export function createTramCurve() {
  const y = GROUND_Y + 0.03;
  const pts = [
    new THREE.Vector3(-0.35, y, 5.9),
    new THREE.Vector3( 0.05, y, 3.8),
    new THREE.Vector3(-0.10, y, 1.9),
    new THREE.Vector3(-1.35, y, 0.95),
    new THREE.Vector3(-3.35, y, 0.95),
    new THREE.Vector3(-4.85, y, 2.15),
    new THREE.Vector3(-4.95, y, 4.35),
    new THREE.Vector3(-3.35, y, 6.05),
    new THREE.Vector3(-1.65, y, 6.45),
  ];
  return new THREE.CatmullRomCurve3(pts, true, 'centripetal', 0.5);
}

// Master Frozen Canal Centerline in globeGroup local XZ coordinates
// Curves sweeping from East-South-East arch, across the North-East and North behind the Clock Tower,
// out to a West stone arch.
export function createCanalCurve() {
  const y = CANAL_ICE_Y;
  const pts = [
    new THREE.Vector3( 8.2, y,  1.2),
    new THREE.Vector3( 6.4, y, -0.6),
    new THREE.Vector3( 4.4, y, -2.5),
    new THREE.Vector3( 2.0, y, -4.1),
    new THREE.Vector3(-0.7, y, -4.75),
    new THREE.Vector3(-3.5, y, -4.2),
    new THREE.Vector3(-5.8, y, -2.6),
    new THREE.Vector3(-7.9, y, -0.7),
  ];
  return new THREE.CatmullRomCurve3(pts, false, 'centripetal', 0.5);
}

// Helper: distance from 2D point (x, z) to a sampled polyline
export function distanceToCurveXZ(x, z, samples) {
  let minD = Infinity;
  let bestIdx = 0;
  for (let i = 0; i < samples.length; i++) {
    const dx = x - samples[i].x;
    const dz = z - samples[i].z;
    const d = Math.hypot(dx, dz);
    if (d < minD) {
      minD = d;
      bestIdx = i;
    }
  }
  return { dist: minD, idx: bestIdx };
}

// Globe shake animation state evaluated deterministically at time t (seconds)
// Strictly aligned to updated side-by-side timing spec:
// 0:00-0:02.0 push -> 0:02.0-0:03.5 vigorous shake & snow explosion -> 0:03.5 glass entry!
export function getGlobeMotion(t) {
  // Envelope for lift (1.96 s -> 3.42 s)
  const liftUp = smootherstep(1.94, 2.22, t);
  const liftDown = 1.0 - smootherstep(3.04, 3.40, t);
  const liftEnv = liftUp * liftDown;

  // Vigorous energetic shake envelope (2.00 s -> 3.28 s)
  const shakeIn = smootherstep(1.98, 2.22, t);
  const shakeOut = 1.0 - smootherstep(2.96, 3.30, t);
  const shakeEnv = shakeIn * shakeOut;

  // Snappy, weighty multi-axis shake (3 energetic cycles inside the 1.5s shake window!)
  const phase = (t - 1.98) * Math.PI * 2.0;
  const shakeX = Math.sin(phase * 2.45) * 0.68 * shakeEnv;
  const shakeY = Math.sin(phase * 4.9 + 0.5) * 0.48 * shakeEnv;
  const shakeZ = Math.cos(phase * 1.95) * 0.28 * shakeEnv;

  const rotZ = Math.sin(phase * 2.45 + 0.25) * 0.26 * shakeEnv;
  const rotX = Math.cos(phase * 2.05 - 0.3) * 0.15 * shakeEnv;
  const rotY = Math.sin(phase * 1.4) * 0.14 * shakeEnv;

  // Crisp landing settle micro-bounce right as globe sets back onto walnut desk (3.32 - 3.50 s)
  let settleY = 0;
  if (t > 3.30 && t < 3.50) {
    const u = (t - 3.30) / 0.20;
    settleY = Math.abs(Math.sin(u * Math.PI * 1.5)) * (1 - u) * (1 - u) * 0.08;
  }

  return {
    pos: new THREE.Vector3(
      shakeX,
      GLOBE_REST_Y + liftEnv * 1.50 + shakeY + settleY,
      shakeZ
    ),
    rot: new THREE.Euler(rotX, rotY, rotZ, 'YXZ'),
    liftEnv,
    shakeEnv,
    // Approximate normalized shake energy for snow impulse & audio sync
    shakeEnergy: shakeEnv * (0.55 + 0.45 * Math.abs(Math.cos(phase * 2.45))),
  };
}
