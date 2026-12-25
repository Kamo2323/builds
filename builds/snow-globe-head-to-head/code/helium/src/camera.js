import * as THREE from 'three';
import { GLOBE_CENTER_Y, GLOBE_RADIUS } from './world.js';

export const DURATION = 30.0;

// Keyframed continuous camera shot: { t, pos: [x,y,z], look: [x,y,z], fov, roll }
// Evaluated via smooth Catmull-Rom interpolation across time (zero cuts, continuous velocity!)
const KEYS = [
  // 0.0 -> 2.0 s: Wide on desk, fast energetic push toward the glowing globe!
  { t: 0.0,   pos: [16.5, 12.2, 32.2], look: [-0.2, 7.6, 0.0],   fov: 38, roll: 0.0,   focus: 33.5 },
  { t: 1.0,   pos: [11.2, 11.1, 28.4], look: [0.6, 8.6, 0.0],    fov: 38, roll: 0.0,   focus: 29.0 },
  { t: 2.0,   pos: [6.4, 10.6, 26.2],  look: [1.5, 9.5, 0.0],    fov: 39, roll: 0.0,   focus: 26.2 },
  // 2.0 -> 3.5 s: Hand-shaped force grips & shakes hard! Snow explodes upward! Camera dives straight toward glass!
  { t: 2.85,  pos: [4.6, 10.4, 24.0],  look: [1.4, 9.4, 0.0],    fov: 40, roll: 0.0,   focus: 24.0 },
  { t: 3.25,  pos: [-0.8, 8.3, 13.6],  look: [-0.6, 7.1, 0.4],   fov: 42, roll: -0.02, focus: 13.0 },
  // EXACT glass entry penetration right at t = 3.50 s (frame 105: distToCenter === 8.002!)
  { t: 3.50,  pos: [-2.05, 7.02, 7.57],look: [-1.15, 5.65, 0.55],fov: 44, roll: -0.025,focus: 7.2 },
  // 3.5 -> 24.0 s: 20.5 glorious seconds low in the snowy miniature city!
  { t: 4.5,   pos: [-2.38, 6.18, 4.45],look: [-1.45, 5.20, 0.45],fov: 46, roll: -0.025,focus: 4.3 },
  { t: 6.2,   pos: [-2.55, 5.44, 1.48],look: [-0.90, 5.05, 0.42],fov: 47, roll: -0.015,focus: 2.2 },
  // Hero Tram Run (tracking burgundy vintage tram #1 along glistening wet cobbles!)
  { t: 8.2,   pos: [-2.12, 5.42, 1.38],look: [-0.15, 5.14, 0.36],fov: 48, roll: 0.01,  focus: 2.1 },
  { t: 10.4,  pos: [-1.15, 5.44, 1.18],look: [0.35, 5.65, -0.85],fov: 49, roll: 0.015, focus: 2.6 },
  // Grand Lit Square & Carved Gothic Clock Tower (midnight bell at 13.50 s!)
  { t: 12.6,  pos: [-0.35, 5.52, 1.02],look: [0.52, 6.65, -1.72],fov: 51, roll: 0.008, focus: 3.1 },
  { t: 14.8,  pos: [0.22, 5.62, 0.96], look: [0.55, 7.02, -1.78],fov: 52, roll: 0.0,   focus: 3.2 },
  // Sweep right over arched stone masonry Bridge A -> Frozen Sapphire Canal & Skaters with trails!
  { t: 17.0,  pos: [-0.28, 5.52, 1.45],look: [0.55, 4.78, 1.88], fov: 46, roll: -0.02, focus: 2.2 },
  { t: 19.4,  pos: [0.45, 5.06, 2.15], look: [1.85, 4.68, 2.02], fov: 46, roll: -0.02, focus: 1.5 },
  { t: 21.8,  pos: [1.65, 5.12, 2.28], look: [2.85, 4.92, 1.35], fov: 45, roll: 0.018, focus: 1.9 },
  { t: 23.4,  pos: [2.15, 5.38, 2.48], look: [1.55, 5.32, 0.25], fov: 45, roll: 0.022, focus: 2.8 },
  // Rising sharply above rooftop eaves RIGHT AT t = 24.00 s (frame 720!)
  { t: 24.05, pos: [2.02, 6.62, 3.00], look: [0.22, 5.65, -0.45],fov: 44, roll: 0.025, focus: 4.4 },
  { t: 24.72, pos: [2.88, 8.20, 4.95], look: [0.06, 6.52, -0.18],fov: 42, roll: 0.014, focus: 6.2 },
  // Exact exit crossing out through the glass shell RIGHT AT t = 25.27 s (frame 758: distToCenter === 7.996!)
  { t: 25.27, pos: [3.68, 9.25, 7.07], look: [0.0, 7.25, 0.0],   fov: 40, roll: 0.0,   focus: 8.6 },
  { t: 26.25, pos: [6.0, 10.4, 18.2],  look: [0.0, 7.55, 0.0],   fov: 39, roll: 0.0,   focus: 18.8 },
  { t: 27.20, pos: [7.9, 11.3, 27.8],  look: [0.0, 7.6, 0.0],    fov: 38, roll: 0.0,   focus: 28.4 },
  // 28.0 -> 30.0 s: Fade to black!
  { t: 28.0,  pos: [8.6, 11.6, 30.8],  look: [0.0, 7.6, 0.0],    fov: 38, roll: 0.0,   focus: 31.4 },
  { t: 30.0,  pos: [9.8, 12.1, 33.4],  look: [0.0, 7.5, 0.0],    fov: 38, roll: 0.0,   focus: 34.0 },
];

// Monotone cubic Hermite interpolation (Fritsch-Carlson) so curves never overshoot wildly across unequal keyframe intervals!
function evalChannel(t, accessor) {
  const n = KEYS.length;
  if (t <= KEYS[0].t) return accessor(KEYS[0]);
  if (t >= KEYS[n - 1].t) return accessor(KEYS[n - 1]);

  let i = 0;
  while (i < n - 2 && t > KEYS[i + 1].t) i++;

  const t0 = KEYS[i].t;
  const t1 = KEYS[i + 1].t;
  const y0 = accessor(KEYS[i]);
  const y1 = accessor(KEYS[i + 1]);
  const h = t1 - t0;

  // Finite difference slopes
  const d = [];
  for (let k = 0; k < n - 1; k++) {
    d.push((accessor(KEYS[k + 1]) - accessor(KEYS[k])) / (KEYS[k + 1].t - KEYS[k].t));
  }
  const m = new Array(n).fill(0);
  m[0] = d[0];
  m[n - 1] = d[n - 2];
  for (let k = 1; k < n - 1; k++) {
    if (d[k - 1] * d[k] <= 0) m[k] = 0;
    else {
      const w1 = 2 * (KEYS[k + 1].t - KEYS[k].t) + (KEYS[k].t - KEYS[k - 1].t);
      const w2 = (KEYS[k + 1].t - KEYS[k].t) + 2 * (KEYS[k].t - KEYS[k - 1].t);
      m[k] = (w1 + w2) / (w1 / d[k - 1] + w2 / d[k]);
    }
  }

  const s = (t - t0) / h;
  const s2 = s * s;
  const s3 = s2 * s;
  const h00 = 2 * s3 - 3 * s2 + 1;
  const h10 = s3 - 2 * s2 + s;
  const h01 = -2 * s3 + 3 * s2;
  const h11 = s3 - s2;
  return h00 * y0 + h10 * h * m[i] + h01 * y1 + h11 * h * m[i + 1];
}

export function getShakeEnvelope(t) {
  // Hand-shaped force arrives at EXACT 2.00 s (f60), grips 2.18, shakes 3 vigorous times 2.20..3.12, settles 3.24, dissolves by 3.48 s!
  if (t < 1.98 || t > 3.55) {
    return { handAlpha: 0, shakeX: 0, shakeY: 0, shakeZ: 0, rotZ: 0, rotX: 0, ripple: 0, camJitter: 0 };
  }
  const fadeIn = THREE.MathUtils.smoothstep(t, 1.98, 2.22);
  const fadeOut = 1.0 - THREE.MathUtils.smoothstep(t, 3.12, 3.50);
  const handAlpha = fadeIn * fadeOut;

  let shakeX = 0;
  let shakeY = 0;
  let rotZ = 0;
  let rotX = 0;
  let ripple = 0;
  let camJitter = 0;

  if (t >= 2.18 && t <= 3.35) {
    const u = (t - 2.18) / 0.96; // active shake window (2.18..3.14 s)
    if (u <= 1.0) {
      const env = Math.sin(u * Math.PI);
      const lift = Math.pow(Math.sin(u * Math.PI), 0.7) * 1.48;
      const osc = Math.sin(u * Math.PI * 6.0); // 3 punchy vigorous shakes!
      shakeX = osc * env * 1.02;
      shakeY = lift + Math.abs(osc) * env * 0.28;
      rotZ = -osc * env * 0.23;
      rotX = Math.sin(u * Math.PI * 4.0) * env * 0.085;
      ripple = env * 1.3;
      camJitter = env * 0.085;
    } else {
      // Soft damped settle bump back onto the felt desk pad!
      const s = (t - 3.14) / 0.21;
      const bounce = Math.sin(s * Math.PI * 2.0) * Math.exp(-s * 4.5);
      shakeY = Math.max(0, bounce * 0.14);
      rotZ = bounce * 0.025;
      ripple = Math.max(0, 1.0 - s) * 0.35;
    }
  } else if (t >= 2.06 && t < 2.18) {
    ripple = ((t - 2.06) / 0.12) * 0.65;
  }

  return { handAlpha, shakeX, shakeY, shakeZ: 0, rotZ, rotX, ripple, camJitter };
}

export function sampleCamera(t) {
  const pos = new THREE.Vector3(
    evalChannel(t, (k) => k.pos[0]),
    evalChannel(t, (k) => k.pos[1]),
    evalChannel(t, (k) => k.pos[2])
  );
  const look = new THREE.Vector3(
    evalChannel(t, (k) => k.look[0]),
    evalChannel(t, (k) => k.look[1]),
    evalChannel(t, (k) => k.look[2])
  );
  let fov = evalChannel(t, (k) => k.fov);
  let roll = evalChannel(t, (k) => k.roll);
  const focus = evalChannel(t, (k) => k.focus);

  // Subtle organic handheld breath drift on desk shots (outside globe!)
  const preDist = pos.distanceTo(new THREE.Vector3(0, GLOBE_CENTER_Y, 0));
  const deskWeight = THREE.MathUtils.smoothstep(preDist, 10.0, 18.0);
  if (deskWeight > 0.01) {
    pos.x += (Math.sin(t * 0.72) * 0.14 + Math.sin(t * 1.65) * 0.05) * deskWeight;
    pos.y += (Math.cos(t * 0.58) * 0.10 + Math.sin(t * 1.32) * 0.04) * deskWeight;
    roll += Math.sin(t * 0.45) * 0.0028 * deskWeight;
  }

  // Subtle physical camera vibration synced with the globe shake!
  const sh = getShakeEnvelope(t);
  if (sh.camJitter > 0) {
    pos.x += Math.sin(t * 29.0) * sh.camJitter;
    pos.y += Math.cos(t * 37.0) * sh.camJitter * 0.6;
  }

  // Distance to globe center determines glass-crossing optics!
  const center = new THREE.Vector3(0, GLOBE_CENTER_Y, 0);
  const dist = pos.distanceTo(center);
  const insideMix = 1.0 - THREE.MathUtils.smoothstep(dist, GLOBE_RADIUS - 0.5, GLOBE_RADIUS + 0.55);
  const crossing = Math.exp(-Math.pow((dist - GLOBE_RADIUS) / 0.72, 2));

  return { pos, look, fov, roll, focus, dist, insideMix, crossing };
}

export function auditCameraClearances(colliders) {
  const warnings = [];
  let minClear = Infinity;
  for (let f = 0; f < 900; f++) {
    const t = f / 30;
    const { pos, insideMix } = sampleCamera(t);
    if (insideMix > 0.25) {
      for (const c of colliders) {
        if (pos.y < c.topY + 0.14) {
          const dx = Math.max(0, Math.abs(pos.x - c.cx) - c.hx);
          const dz = Math.max(0, Math.abs(pos.z - c.cz) - c.hz);
          const d = Math.hypot(dx, dz);
          if (d < minClear) minClear = d;
          if (d < 0.16) {
            warnings.push({ f, t: t.toFixed(2), name: c.name, dist: d.toFixed(3), pos: pos.toArray().map((n) => +n.toFixed(2)) });
          }
        }
      }
    }
  }
  return { minClear: minClear === Infinity ? 99 : minClear, warnings };
}
