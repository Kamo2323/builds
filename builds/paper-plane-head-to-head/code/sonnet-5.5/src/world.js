// Shared world definition: canyon profile tables, sun, flight path, plane attitude and cameras.
// Runs in Node (planning/clearance checks) and in the browser (uploaded to the shader as a data texture).
// Everything is deterministic and closed-form; there is no randomness except fixed hash functions.

export const FPS = 60;
export const DURATION = 20;
export const FRAMES = 1200;

// ----- constants of the world (metres, y up, canyon runs towards +z, sun is ahead and to +x) -----
export const WORLD = {
  waterY: 0.0,
  topY: 36.0,          // plateau (rim) height
  zMin: -24, zMax: 1000,
  headZ: 3.0,          // canyon head (rim ledge is just behind it)
  sunAzimuthDeg: 27,   // azimuth of the sun measured from +z towards +x
  sunElevationDeg: 15,
  slotEndZ: 54,        // slot opens into the river canyon from here
  riverStartZ: 50,
  slab: { z: 88.6, u: -2.45, top: 0.55, hu: 1.10, hz: 0.85 }, // flat landing rock, canyon coordinates (u across, z along)
};

export function sunDir() {
  const a = WORLD.sunAzimuthDeg * Math.PI / 180, e = WORLD.sunElevationDeg * Math.PI / 180;
  return [Math.sin(a) * Math.cos(e), Math.sin(e), Math.cos(a) * Math.cos(e)];
}

const clamp = (x, a, b) => Math.min(b, Math.max(a, x));
const sstep = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
const mix = (a, b, t) => a + (b - a) * t;

// ---------------------------------------------------------------------------------------------
// Canyon profile table. N samples along z. Two channels packed as RGBA32F rows.
// row0: xc (centreline x), w0 (half width at floor level), taper (half-width gain per metre height), floorSlot
// row1: riverQ (river centre offset from xc), riverW (river half width), bankH (bank height), dust
// ---------------------------------------------------------------------------------------------
export const PROF_N = 4096;

function slotHeadingDeg(z) {
  // heading of the canyon axis, degrees from +z towards +x. The whole canyon runs roughly along the sun azimuth
  // so low sun streams down the slot and shafts appear wherever the walls bend.
  const slot = 1 - sstep(48, 78, z);
  const wind = 22 + 12 * Math.sin(0.155 * z + 0.4) + 6 * Math.sin(0.41 * z + 2.0);
  const river = 27 + 3 * Math.sin(0.03 * z + 0.6) + 0 * sstep(230, 330, z);
  return mix(river, wind, slot);
}

export function buildProfile() {
  const N = PROF_N, z0 = WORLD.zMin, z1 = WORLD.zMax;
  const data = new Float32Array(N * 4 * 3);
  const dz = (z1 - z0) / (N - 1);
  // integrate heading for centreline
  let x = 0;
  // start so that xc(3)=0
  const xs = new Float64Array(N);
  for (let i = 0; i < N; i++) {
    const z = z0 + i * dz;
    const h = slotHeadingDeg(z) * Math.PI / 180;
    if (i > 0) x += Math.tan(h) * dz;
    xs[i] = x;
  }
  const iHead = Math.round((WORLD.headZ - z0) / dz);
  const xOff = xs[iHead];
  for (let i = 0; i < N; i++) {
    const z = z0 + i * dz;
    const slot = 1 - sstep(WORLD.riverStartZ + 4, WORLD.slotEndZ + 28, z);
    const open = sstep(WORLD.riverStartZ - 2, WORLD.slotEndZ + 24, z);
    const w0s = 1.55 + 0.45 * Math.sin(0.2 * z + 0.3) + 0.4 * Math.sin(0.51 * z + 1.7) + 0.25 * Math.sin(1.1 * z);
    const w0r = 12.5 + 2.2 * Math.sin(0.045 * z + 1) + 1.5 * Math.sin(0.11 * z + 0.4);
    const w0 = mix(w0s, w0r, Math.pow(open, 1.35));
    const taperS = 0.115 + 0.03 * Math.sin(0.13 * z + 1.0);
    const taperR = 0.13 + 0.02 * Math.sin(0.07 * z);
    const taper = mix(taperS, taperR, open);
    // slot floor: descends from the head to the river level
    const fs = 13.0 - 12.2 * sstep(WORLD.headZ + 2, WORLD.riverStartZ + 6, z) + 0.35 * Math.sin(0.33 * z) * slot;
    const bankH = 0.95 + 0.25 * Math.sin(0.07 * z + 0.8) + 0.1 * Math.sin(0.31 * z) - 0.80 * Math.exp(-Math.pow((z - 88.6) / 7.5, 2));
    const riverW = 6.2 * sstep(WORLD.riverStartZ + 2, WORLD.riverStartZ + 40, z) * (1 + 0.14 * Math.sin(0.06 * z));
    const riverQ = 3.6 * sstep(52, 92, z) - 3.4 * sstep(125, 215, z) + 0.7 * Math.sin(0.09 * z + 0.5) * open;
    const dust = 0.6 + 0.4 * slot;
    const o = i * 4;
    data[o] = xs[i] - xOff; data[o + 1] = w0; data[o + 2] = taper; data[o + 3] = mix(fs, bankH, sstep(WORLD.riverStartZ - 4, WORLD.riverStartZ + 14, z));
    const o2 = N * 4 + i * 4;
    data[o2] = riverQ; data[o2 + 1] = riverW; data[o2 + 2] = bankH; data[o2 + 3] = dust;
    const o3 = N * 8 + i * 4;
    const hd = slotHeadingDeg(z) * Math.PI / 180;
    data[o3] = Math.tan(hd); data[o3 + 1] = slot; data[o3 + 2] = open; data[o3 + 3] = 0;
  }
  return { data, N, z0, z1, dz };
}

let _P = null;
export function prof() { if (!_P) _P = buildProfile(); return _P; }

export function profAt(z) {
  const P = prof();
  const f = clamp((z - P.z0) / P.dz, 0, P.N - 1.0001);
  const i = Math.floor(f), t = f - i;
  const g = (row, c) => {
    const o = row * P.N * 4;
    return mix(P.data[o + i * 4 + c], P.data[o + (i + 1) * 4 + c], t);
  };
  return { xc: g(0, 0), w0: g(0, 1), taper: g(0, 2), floor: g(0, 3), riverQ: g(1, 0), riverW: g(1, 1), bankH: g(1, 2), dust: g(1, 3), dxc: g(2, 0), slot: g(2, 1), open: g(2, 2) };
}

// approximate half width available at height y and z (macro shape only, no noise)
export function halfWidthAt(z, y) {
  const p = profAt(z);
  const h = Math.max(0, y - p.floor);
  return p.w0 + p.taper * Math.min(h, 34);
}

// ---------------------------------------------------------------------------------------------
// Flight path (keyframed in canyon coordinates), attitude from kinematics, wobble, landing.
// ---------------------------------------------------------------------------------------------
// keys: t, z, u (lateral offset from centreline, metres), y (world height)
const KEYS = [
  [0.0, 2.05, 0.10, 36.045],
  [1.0, 2.05, 0.10, 36.045],
  [1.6, 2.20, 0.12, 36.16],
  [2.05, 2.85, 0.20, 36.36],
  [2.5, 4.30, 0.25, 36.36],
  [3.0, 6.20, 0.30, 35.92],
  [4.0, 11.4, 0.25, 33.4],
  [5.0, 19.3, 0.05, 28.7],
  [6.0, 28.2, -0.20, 23.2],
  [7.0, 36.9, -0.10, 17.9],
  [8.0, 45.2, 0.15, 12.7],
  [9.0, 53.2, 0.55, 8.0],
  [9.6, 58.0, 0.70, 3.6],
  [10.2, 62.8, 0.85, 1.5],
  [11.0, 68.4, 1.10, 0.78],
  [12.0, 74.5, 1.80, 0.56],
  [13.0, 80.0, 2.55, 0.48],
  [14.0, 84.9, 3.10, 0.52],
  [15.0, 87.9, 1.60, 1.15],
  [15.8, 89.9, -0.20, 1.75],
  [16.4, 90.9, -1.20, 1.98],
  [17.0, 90.45, -1.50, 1.78],
  [17.6, 89.85, -1.85, 1.30],
  [18.2, 89.23, -2.20, 0.84],
  [18.6, 88.79, -2.38, 0.64],
  [19.0, 88.60, -2.45, 0.585],
  [20.0, 88.60, -2.45, 0.585],
];

function catmull(keys, col, t) {
  // non-uniform Catmull-Rom (tangents by finite difference) with clamped ends
  const n = keys.length;
  let i = 0;
  while (i < n - 2 && t > keys[i + 1][0]) i++;
  const k0 = keys[Math.max(i - 1, 0)], k1 = keys[i], k2 = keys[i + 1], k3 = keys[Math.min(i + 2, n - 1)];
  const dt = k2[0] - k1[0];
  const u = clamp((t - k1[0]) / dt, 0, 1);
  const m1 = (k2[col] - k0[col]) / Math.max(k2[0] - k0[0], 1e-6) * dt;
  const m2 = (k3[col] - k1[col]) / Math.max(k3[0] - k1[0], 1e-6) * dt;
  const u2 = u * u, u3 = u2 * u;
  return (2 * u3 - 3 * u2 + 1) * k1[col] + (u3 - 2 * u2 + u) * m1 + (-2 * u3 + 3 * u2) * k2[col] + (u3 - u2) * m2;
}

export function planeBase(t) {
  const z = catmull(KEYS, 1, t), u = catmull(KEYS, 2, t), y = catmull(KEYS, 3, t);
  const xc = profAt(z).xc;
  return [xc + u, y, z];
}

// Pre-integrate attitude with first-order lags at a fine step so filters are deterministic.
const SIM_DT = 1 / 480;
let _sim = null;
function simulate() {
  if (_sim) return _sim;
  const n = Math.round(DURATION / SIM_DT) + 2;
  const g = 9.81;
  const out = new Float32Array(n * 13); // t, px,py,pz, vx,vy,vz, yaw,pitch,roll, speed, alpha, flutter
  let rollF = 0, yawF = null, pitchF = 0, prevYaw = null;
  const P0 = planeBase(0);
  for (let i = 0; i < n; i++) {
    const t = i * SIM_DT;
    const p = planeBase(t), p2 = planeBase(t + 1 / 240), p1 = planeBase(Math.max(t - 1 / 240, 0));
    const v = [(p2[0] - p1[0]) * 120, (p2[1] - p1[1]) * 120, (p2[2] - p1[2]) * 120];
    const sp = Math.hypot(v[0], v[1], v[2]);
    const spH = Math.hypot(v[0], v[2]);
    let yawT = spH > 0.25 ? Math.atan2(v[0], v[2]) : (yawF ?? Math.atan2(0.2, 1));
    if (yawF == null) yawF = yawT;
    // unwrap
    let dy = yawT - yawF; while (dy > Math.PI) dy -= 2 * Math.PI; while (dy < -Math.PI) dy += 2 * Math.PI;
    const yawNew = yawF + dy * (1 - Math.exp(-SIM_DT / 0.10));
    const yawRate = (yawNew - yawF) / SIM_DT;
    yawF = yawNew;
    const gamma = Math.atan2(v[1], Math.max(spH, 1e-3));
    // coordinated turn bank
    const bankT = clamp(0.7 * Math.atan2(Math.max(sp, 1.0) * yawRate, g), -0.62, 0.62);
    rollF += (bankT - rollF) * (1 - Math.exp(-SIM_DT / 0.22));
    // angle of attack from lift = weight*cos(gamma): CL = 2 W cos / (rho S v^2), CL_alpha ~ 2.4
    const W = 0.049, rho = 1.2, S = 0.026;
    const CL = 2 * W * Math.max(Math.cos(gamma), 0.2) / (rho * S * Math.max(sp * sp, 2.0));
    const alpha = clamp(CL / 2.4, 0, 0.15);
    let pitchT = clamp(gamma + alpha * 0.8, -0.62, 0.50);
    pitchF += (pitchT - pitchF) * (1 - Math.exp(-SIM_DT / 0.16));
    // wobble: phugoid + short period + dutch roll, amplitude grows with speed, strong during gust, damped at rest
    const flying = sstep(1.2, 2.2, t) * (1 - sstep(18.3, 18.9, t));
    const gust = Math.exp(-Math.pow((t - 1.65) / 0.45, 2));
    const spk = clamp(sp / 8, 0.15, 1.2);
    const wobPitch = flying * spk * (0.030 * Math.sin(2 * Math.PI * 0.42 * t + 0.7) + 0.011 * Math.sin(2 * Math.PI * 2.3 * t + 2.0)) + 0.022 * gust * Math.sin(2 * Math.PI * 1.6 * t);
    const wobRoll = flying * spk * (0.060 * Math.sin(2 * Math.PI * 0.55 * t + 1.3) + 0.022 * Math.sin(2 * Math.PI * 1.9 * t + 0.4)) + 0.075 * gust * Math.sin(2 * Math.PI * 1.1 * t + 0.4);
    const wobYaw = flying * spk * (0.020 * Math.sin(2 * Math.PI * 0.5 * t + 2.2) + 0.008 * Math.sin(2 * Math.PI * 2.1 * t));
    // resting pose on ledge / slab
    const restA = 1 - sstep(1.0, 1.35, t);
    const restB = sstep(18.6, 19.1, t);
    let yaw = yawF + wobYaw, pitch = pitchF + wobPitch, roll = rollF + wobRoll;
    // rest on ledge: nose slightly up, wing tilted, pointing to +z / sun-ward
    const yawRest0 = Math.atan2(0.12, 1), pitchRest0 = 0.045, rollRest0 = 0.03;
    if (restA > 0) { yaw = mix(yaw, yawRest0, restA); pitch = mix(pitch, pitchRest0, restA); roll = mix(roll, rollRest0, restA); }
    // landed: nose slightly up, one wing tip resting, heading from the touchdown glide
    if (restB > 0) { pitch = mix(pitch, 0.035 + 0.006 * Math.sin(2 * Math.PI * 0.7 * t), restB); roll = mix(roll, -0.075 + 0.008 * Math.sin(2 * Math.PI * 0.55 * t + 1.0), restB); }
    const o = i * 13;
    out[o] = t; out[o + 1] = p[0]; out[o + 2] = p[1]; out[o + 3] = p[2];
    out[o + 4] = v[0]; out[o + 5] = v[1]; out[o + 6] = v[2];
    out[o + 7] = yaw; out[o + 8] = pitch; out[o + 9] = roll; out[o + 10] = sp; out[o + 11] = alpha;
    out[o + 12] = Math.max(flying * spk, 0.16 * restB);
  }
  _sim = { out, n };
  return _sim;
}

export function planeState(t) {
  const { out, n } = simulate();
  const f = clamp(t / SIM_DT, 0, n - 2.001), i = Math.floor(f), a = f - i;
  const g = (c) => mix(out[i * 13 + c], out[(i + 1) * 13 + c], a);
  const st = { pos: [g(1), g(2), g(3)], vel: [g(4), g(5), g(6)], yaw: g(7), pitch: g(8), roll: g(9), speed: g(10), alpha: g(11), flutter: g(12) };
  return st;
}

// orientation basis for a plane state: forward, up, right (world space)
export function planeBasis(st) {
  const cy = Math.cos(st.yaw), sy = Math.sin(st.yaw), cp = Math.cos(st.pitch), sp = Math.sin(st.pitch), cr = Math.cos(st.roll), sr = Math.sin(st.roll);
  // heading forward (horizontal) and right
  const fh = [sy, 0, cy], rh = [cy, 0, -sy];
  // pitch
  const f = [fh[0] * cp, sp, fh[2] * cp];
  const u0 = [-fh[0] * sp, cp, -fh[2] * sp];
  // roll about forward axis: right' = rh*cr - u0*sr ; up' = u0*cr + rh*sr   (positive roll = right wing down)
  const right = [rh[0] * cr - u0[0] * sr, -u0[1] * sr, rh[2] * cr - u0[2] * sr];
  const up = [u0[0] * cr + rh[0] * sr, u0[1] * cr, u0[2] * cr + rh[2] * sr];
  return { f, u: up, r: right };
}

// ---------------------------------------------------------------------------------------------
// Plane geometry: a classic paper dart built from flat facets. local x forward, y up, z right.
// 12 triangles. Wing tips flutter; creases are visible as facet changes.
// ---------------------------------------------------------------------------------------------
export const PLANE_TRIS = 14;
export function planeLocalTris(flutterAmt, time) {
  const L = 0.14;          // half length
  const B = 0.078;         // half span
  const wingY = 0.012;     // dihedral rise of wing tips
  const keel = 0.032;      // keel depth at tail
  const fl = (ph, f) => flutterAmt * (0.0035 * Math.sin(time * 2 * Math.PI * f + ph) + 0.0018 * Math.sin(time * 2 * Math.PI * (f * 1.9) + ph * 2.1));
  const nose = [L, -0.004, 0];
  const tailC = [-L, -keel * 0.55, 0];        // bottom fold line at the tail
  const tailTop = [-L, 0.0, 0];               // top of keel at tail = wing root trailing edge
  const noseTop = [L * 0.78, 0.004, 0];
  // wing tips (trailing outer corners)
  const tipL = [-L, wingY + fl(0.3, 6.8), -B], tipR = [-L, wingY + fl(1.9, 7.4), B];
  // mid-leading-edge crease points (the winglet fold)
  const midL = [L * 0.05, 0.006 + fl(0.9, 6.1) * 0.4, -B * 0.62], midR = [L * 0.05, 0.006 + fl(2.4, 6.5) * 0.4, B * 0.62];
  // wing root line points on the centre fold
  const rootMid = [0.0, 0.0, 0];
  const tris = [];
  // left wing: nose, rootMid... split into three facets so creases show
  tris.push([noseTop, midL, rootMid]);
  tris.push([rootMid, midL, tipL]);
  tris.push([rootMid, tipL, tailTop]);
  // right wing
  tris.push([noseTop, rootMid, midR]);
  tris.push([rootMid, tipR, midR]);
  tris.push([rootMid, tailTop, tipR]);
  // upper centre fold strip (the body ridge)
  tris.push([nose, noseTop, rootMid]);
  // keel (two layers visible: left and right faces slightly apart)
  const kl = 0.0035;
  tris.push([nose, [0.0, -keel * 0.35, -kl], tailC]);
  tris.push([nose, [0.0, -keel * 0.35, kl], tailC].slice().reverse());
  tris.push([nose, tailC, rootMid]);
  tris.push([tailC, tailTop, rootMid]);
  // little rear fold flaps (elevons): slightly raised
  const e = 0.010;
  tris.push([[-L * 0.80, 0.004, -B * 0.55], tipL, [-L, 0.006 + e + fl(0.5, 8.1), -B * 0.30]]);
  tris.push([[-L * 0.80, 0.004, B * 0.55], [-L, 0.006 + e + fl(2.0, 8.6), B * 0.30], tipR]);
  tris.push([rootMid, [-L * 0.80, 0.004, -B * 0.55], [-L * 0.80, 0.004, B * 0.55]]);
  return tris;
}

// world-space triangle vertices for a given time (flattened array of PLANE_TRIS*3 vec3)
export function planeWorldTris(t) {
  const st = planeState(t);
  const b = planeBasis(st);
  const tris = planeLocalTris(st.flutter, t);
  // keep the plane resting on its keel when on the ground: offset is already in keyframes
  const out = new Float32Array(PLANE_TRIS * 9);
  let k = 0;
  for (const tri of tris) for (const v of tri) {
    out[k++] = st.pos[0] + b.f[0] * v[0] + b.u[0] * v[1] + b.r[0] * v[2];
    out[k++] = st.pos[1] + b.f[1] * v[0] + b.u[1] * v[1] + b.r[1] * v[2];
    out[k++] = st.pos[2] + b.f[2] * v[0] + b.u[2] * v[1] + b.r[2] * v[2];
  }
  return out;
}

// ---------------------------------------------------------------------------------------------
// Camera. Authored per shot with critically damped follow, then blended between shots.
// ---------------------------------------------------------------------------------------------
function v3sub(a, b) { return [a[0] - b[0], a[1] - b[1], a[2] - b[2]]; }
function v3add(a, b) { return [a[0] + b[0], a[1] + b[1], a[2] + b[2]]; }
function v3mul(a, s) { return [a[0] * s, a[1] * s, a[2] * s]; }
function v3len(a) { return Math.hypot(a[0], a[1], a[2]); }
function v3norm(a) { const l = v3len(a) || 1; return [a[0] / l, a[1] / l, a[2] / l]; }
function v3cross(a, b) { return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]; }
function v3mix(a, b, t) { return [mix(a[0], b[0], t), mix(a[1], b[1], t), mix(a[2], b[2], t)]; }

// Camera "intent" at time t (before smoothing): desired position and look target, lens settings.
function cameraIntent(t) {
  const st = planeState(t);
  const P = st.pos;
  const bs = planeBasis(st);
  const hv = v3norm([st.vel[0], 0, st.vel[2]].map((x, i) => (Math.hypot(st.vel[0], st.vel[2]) > 0.5 ? x : [Math.sin(st.yaw), 0, Math.cos(st.yaw)][i])));
  const side = [hv[2], 0, -hv[0]]; // right of heading
  let pos, look, fov, focus, fstop;
  // Shot 1 (0..~3): close hero shot on the ledge, camera low behind-left, slow push + drift to the right
  const rest = planeBase(0);
  const s1 = [rest[0] - 0.42 + 0.20 * sstep(0, 3.2, t) - 0.0, rest[1] + 0.085 + 0.05 * sstep(0.8, 3.0, t), rest[2] - 0.52 + 0.20 * sstep(0, 3.2, t)];
  const s1look = v3add(P, [0.0, 0.03 + 0.05 * sstep(1.2, 3, t), 0.07 + 0.2 * sstep(1.8, 3.2, t)]);
  // Shot 2 chase (3..9): behind, a little to the right and above
  const chaseBack = mix(0.85, 1.0, sstep(3, 9, t)), chaseSide = 0.52, chaseUp = 0.36;
  const s2 = v3add(v3add(P, v3mul(hv, -chaseBack)), v3add(v3mul(side, chaseSide), [0, chaseUp, 0]));
  const s2look = v3add(P, v3add(v3mul(v3norm(st.vel), 0.38), [0, 0.11, 0]));
  // Shot 3 skim (9..14): lower, further out to the side
  const back3 = 0.92, side3 = 0.52 + 0.18 * sstep(9, 14, t), up3 = 0.26 + 0.08 * Math.sin((t - 9) * 0.5);
  const s3 = v3add(v3add(P, v3mul(hv, -back3)), v3add(v3mul(side3 > 0 ? side : side, side3), [0, up3, 0]));
  const s3look = v3add(P, v3add(v3mul(v3norm(st.vel), 0.40), [0, 0.07, 0]));
  // Shot 4 (14..18.4): the camera drifts out of the chase onto a low perch upstream and swings round
  // towards the sun side, so the plane turns back to face it with the sun behind the plane.
  const landing = planeBase(19);
  const DA = 8 * Math.PI / 180, D = [Math.sin(DA), 0, Math.cos(DA)], Rr = [-D[2], 0, D[0]];
  const hold = [landing[0] - 1.35 * D[0], landing[1] + 0.20, landing[2] - 1.35 * D[2]];
  const dirSun = v3norm([Math.sin(WORLD.sunAzimuthDeg * Math.PI / 180), 0, Math.cos(WORLD.sunAzimuthDeg * Math.PI / 180)]);
  const sideSun = [dirSun[2], 0, -dirSun[0]];
  // The camera leaves the chase at ~14 s for a low station at the river's edge that sits on the sun line (the
  // apex of the climb crosses the sun disc from here), then arcs round to the hold position as the plane returns.
  const stationU = -1.25, stationZ = 87.3;
  const station = [profAt(stationZ).xc + stationU, 1.0, stationZ];
  const chase4 = v3add(v3add(P, v3mul(hv, -1.35)), v3add(v3mul(side, 0.75), [0, 0.35, 0]));
  const sw = sstep(14.0, 16.5, t);
  const s4 = v3mix(chase4, station, sw);
  const s4look = v3add(P, [0, 0.03, 0]);
  // Shot 5 hold (18.4..20)
  const s5 = hold;
  const s5look = v3add(landing, [-0.13 * Rr[0], 0.17, -0.13 * Rr[2]]);

  // blends
  const b12 = sstep(1.5, 2.4, t), b23 = sstep(8.6, 9.6, t), b34 = sstep(13.4, 14.6, t), b45 = sstep(17.6, 18.6, t);
  pos = s1; look = s1look;
  pos = v3mix(pos, s2, b12); look = v3mix(look, s2look, b12);
  pos = v3mix(pos, s3, b23); look = v3mix(look, s3look, b23);
  pos = v3mix(pos, s4, b34); look = v3mix(look, s4look, b34);
  pos = v3mix(pos, s5, b45); look = v3mix(look, s5look, b45);
  // lens: vertical fov (degrees), focus distance
  fov = 42 + 4 * b12 + 0 * b23 - 22 * sstep(14.4, 16.6, t);
  if (t > 17.6) fov = mix(fov, 32, b45);
  return { pos, look, fov, st };
}

// Follow smoothing: precomputed spring-damper integration along time. Two springs run in parallel: one in world
// space (for the held shots) and one on the offset from the plane (for the chase shots, so there is no steady lag).
const CAM_DT = 1 / 240;
let _cam = null;
function followW(t) { return sstep(1.5, 2.4, t) * (1 - sstep(14.0, 15.6, t)); }
function simCamera() {
  if (_cam) return _cam;
  const n = Math.round(DURATION / CAM_DT) + 2;
  const out = new Float32Array(n * 13);
  let wp = null, wl = null, rp = null, rl = null;
  const vwp = [0, 0, 0], vwl = [0, 0, 0], vrp = [0, 0, 0], vrl = [0, 0, 0];
  for (let i = 0; i < n; i++) {
    const t = i * CAM_DT;
    const c = cameraIntent(t);
    const P = c.st.pos;
    const relP = v3sub(c.pos, P), relL = v3sub(c.look, P);
    if (!wp) { wp = c.pos.slice(); wl = c.look.slice(); rp = relP.slice(); rl = relL.slice(); }
    const w = t < 1.8 ? 14 : (t > 18.4 ? 10 : (t < 3.6 ? 11 : 7.5));
    const wlk = t < 2.4 ? 12 : (t > 18.4 ? 10 : mix(8, 18, sstep(13.8, 14.8, t) * (1 - sstep(17.8, 18.4, t))));
    for (let k = 0; k < 3; k++) {
      let a = w * w * (c.pos[k] - wp[k]) - 2 * w * vwp[k]; vwp[k] += a * CAM_DT; wp[k] += vwp[k] * CAM_DT;
      a = wlk * wlk * (c.look[k] - wl[k]) - 2 * wlk * vwl[k]; vwl[k] += a * CAM_DT; wl[k] += vwl[k] * CAM_DT;
      a = w * w * (relP[k] - rp[k]) - 2 * w * vrp[k]; vrp[k] += a * CAM_DT; rp[k] += vrp[k] * CAM_DT;
      a = wlk * wlk * (relL[k] - rl[k]) - 2 * wlk * vrl[k]; vrl[k] += a * CAM_DT; rl[k] += vrl[k] * CAM_DT;
    }
    const o = i * 13;
    out[o] = wp[0]; out[o + 1] = wp[1]; out[o + 2] = wp[2]; out[o + 3] = wl[0]; out[o + 4] = wl[1]; out[o + 5] = wl[2];
    out[o + 6] = c.fov;
    out[o + 7] = rp[0]; out[o + 8] = rp[1]; out[o + 9] = rp[2]; out[o + 10] = rl[0]; out[o + 11] = rl[1]; out[o + 12] = rl[2];
  }
  _cam = { out, n };
  return _cam;
}

export function cameraAt(t) {
  const { out, n } = simCamera();
  const f = clamp(t / CAM_DT, 0, n - 2.001), i = Math.floor(f), a = f - i;
  const g = (c) => mix(out[i * 13 + c], out[(i + 1) * 13 + c], a);
  const fw = followW(t);
  const Pt = planeState(t).pos;
  const pos = [mix(g(0), Pt[0] + g(7), fw), mix(g(1), Pt[1] + g(8), fw), mix(g(2), Pt[2] + g(9), fw)];
  const look = [mix(g(3), Pt[0] + g(10), fw), mix(g(4), Pt[1] + g(11), fw), mix(g(5), Pt[2] + g(12), fw)];
  const fwd0 = v3norm(v3sub(look, pos));
  // handheld-ish micro motion (very small, low frequency, deterministic) except when held
  const hold = sstep(18.0, 18.8, t);
  const hh = 1 - hold * 0.9;
  const sh = (f1, ph) => Math.sin(2 * Math.PI * f1 * t + ph);
  const yawN = hh * (0.0016 * sh(0.7, 0.3) + 0.0008 * sh(1.9, 2.1)), pitN = hh * (0.0014 * sh(0.9, 1.7) + 0.0007 * sh(2.3, 0.4));
  let fwd = fwd0;
  const right0 = v3norm(v3cross(fwd, [0, 1, 0]));
  fwd = v3norm(v3add(v3add(fwd, v3mul(right0, yawN)), v3mul([0, 1, 0], pitN)));
  const right = v3norm(v3cross(fwd, [0, 1, 0]));
  // slight roll with lateral motion (bank into turns), small
  const up0 = v3cross(right, fwd);
  const roll = hh * (0.012 * sh(0.45, 1.0)) + 0.0;
  const up = v3add(v3mul(up0, Math.cos(roll)), v3mul(right, Math.sin(roll)));
  const right2 = v3norm(v3cross(fwd, up));
  // focus: distance to plane (subject), clamped
  const P = planeState(t).pos;
  const dist = v3len(v3sub(P, pos));
  const focus = Math.max(0.25, dist);
  // lens aperture radius (m): wide open for the macro hero shot, gentle in chase, wider again for the hold
  const aperture = 0.0072 * (1 - sstep(2.2, 3.3, t)) + 0.0022 * sstep(2.2, 3.3, t) * (1 - sstep(17.2, 18.4, t)) + 0.0055 * sstep(17.2, 18.4, t);
  return { pos, fwd, right: right2, up, fov: g(6), focus, aperture };
}

export function shutterTimes(frame, n, shutter = 0.5) {
  // n stratified sample times inside the shutter interval centred on the frame time
  const t0 = frame / FPS;
  const ts = [];
  for (let i = 0; i < n; i++) ts.push(t0 + ((i + 0.5) / n - 0.5) * shutter / FPS);
  return ts;
}

// art-directed haze density multiplier: thinner while the camera looks down the sun line (14.5-18.5 s)
export function hazeScaleAt(t) {
  return 1 - 0.62 * sstep(14.2, 15.8, t) * (1 - sstep(18.0, 19.2, t));
}

// exposure compensation (stops) per time: a camera operator riding the light as the film moves between shots
const EXPO = [[0, -0.15], [2.6, -0.15], [3.8, 0.45], [8.4, 0.5], [10, 0.05], [14, 0.0], [18, -0.15], [20, -0.2]];
export function exposureAt(t) {
  let i = 0;
  while (i < EXPO.length - 2 && t > EXPO[i + 1][0]) i++;
  const a = EXPO[i], b = EXPO[i + 1];
  const u = clamp((t - a[0]) / (b[0] - a[0]), 0, 1);
  const ev = mix(a[1], b[1], u * u * (3 - 2 * u));
  return Math.pow(2, ev);
}
