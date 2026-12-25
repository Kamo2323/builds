// The lighthouse island for "World in a bottle": a craggy rock, a terraced harbour town and a lighthouse, all lit geometry.
// Local frame: y is up, the origin is at the waterline at the island's centre, units are scene units.
// Every motion in update(t) repeats exactly every LOOP seconds.
import * as THREE from 'three';
import { mergeGeometries, mergeVertices } from 'three/addons/utils/BufferGeometryUtils.js';
import { std, LOOP, TAU, rad, clamp, smooth } from './world.js';

const lerp = (a, b, t) => a + (b - a) * t;
const V2 = (x, y) => new THREE.Vector2(x, y);
const V3 = (x, y, z) => new THREE.Vector3(x, y, z);

// ---------- noise ----------
function rng(s) {
  return () => { s = (s + 0x6d2b79f5) | 0; let t = Math.imul(s ^ (s >>> 15), 1 | s); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}
function h3(i, j, k) { let h = Math.imul(i, 374761393) ^ Math.imul(j, 668265263) ^ Math.imul(k, 1440662683); h = Math.imul(h ^ (h >>> 13), 1274126177); h ^= h >>> 16; return (h >>> 0) / 4294967296; }
function noise3(x, y, z) {
  const X = Math.floor(x), Y = Math.floor(y), Z = Math.floor(z);
  let u = x - X, v = y - Y, w = z - Z; u = u * u * (3 - 2 * u); v = v * v * (3 - 2 * v); w = w * w * (3 - 2 * w);
  const a = lerp(h3(X, Y, Z), h3(X + 1, Y, Z), u), b = lerp(h3(X, Y + 1, Z), h3(X + 1, Y + 1, Z), u);
  const c = lerp(h3(X, Y, Z + 1), h3(X + 1, Y, Z + 1), u), d = lerp(h3(X, Y + 1, Z + 1), h3(X + 1, Y + 1, Z + 1), u);
  return lerp(lerp(a, b, v), lerp(c, d, v), w);
}
function fbm(x, y, z, o = 4) { let s = 0, a = 0.5, n = 0, f = 1; for (let i = 0; i < o; i++) { s += a * noise3(x * f + i * 17.17, y * f + i * 5.3, z * f); n += a; a *= 0.5; f *= 2.03; } return s / n; }

// ---------- layout ----------
// The town uses a frame turned by TH so its terraces step down toward +z and +x: u runs along a terrace, v runs downhill.
const TH = rad(24), CU = Math.cos(TH), SU = Math.sin(TH), OX = 0.02, OZ = 0.0;
const town = (u, v) => [OX + u * CU + v * SU, OZ - u * SU + v * CU];
const toUV = (x, z) => { const dx = x - OX, dz = z - OZ; return [dx * CU - dz * SU, dx * SU + dz * CU]; };
// terraces from the top row down to the harbour front: houses stand at the back of each row and a cobbled lane runs along its front
const ROWS = [
  { y: 0.25, v0: -0.255, v1: -0.145, u0: -0.17, u1: 0.09 },
  { y: 0.18, v0: -0.145, v1: -0.035, u0: -0.21, u1: 0.19 },
  { y: 0.115, v0: -0.035, v1: 0.075, u0: -0.27, u1: 0.27 },
  { y: 0.045, v0: 0.075, v1: 0.19, u0: -0.22, u1: 0.37 },
];
const QUAY = { y: 0.045, v0: 0.15, v1: 0.265, u0: 0.03, u1: 0.37 };
const STAIRS = [[0, -0.04], [1, -0.085], [1, 0.095], [2, -0.13], [2, 0.165]]; // [row, u]: a flight from the front of row down to the next row
const LHP = { cx: -0.37, cz: -0.16, rot: 0.35, hu: 0.11, hv: 0.1, rr: 0.07 }; // the lighthouse yard
const padXZ = (p, pu, pv) => [p.cx + pu * Math.cos(p.rot) + pv * Math.sin(p.rot), p.cz - pu * Math.sin(p.rot) + pv * Math.cos(p.rot)];
const LH = (() => { const [x, z] = padXZ(LHP, -0.03, -0.022); return { x, z, y: 0.34 }; })();
const CHP = { cx: 0.335, cz: -0.18, rot: TH - 0.2, hu: 0.066, hv: 0.046, rr: 0.025, y: 0.205 }; // the chapel yard on the east hill
const WP = { cx: -0.34, cz: 0.1, rot: 0.55, hu: 0.078, hv: 0.046, rr: 0.03, y: 0.12 }; // a hamlet on the west slope, facing the ship's approach
const COAST = [[-0.37, -0.15, 0.26], [-0.05, -0.1, 0.27], [0.3, -0.1, 0.21], [-0.2, 0.17, 0.22], [0.08, 0.12, 0.17], [-0.45, 0.08, 0.14], [0.5, -0.02, 0.1]];
const BASIN = { u: 0.2, v: 0.41, ru: 0.17, rv: 0.15 };

const PADS = [];
const rowPad = (r, k) => { const [cx, cz] = town((r.u0 + r.u1) / 2, (r.v0 + r.v1) / 2); return { cx, cz, rot: TH, hu: (r.u1 - r.u0) / 2, hv: (r.v1 - r.v0) / 2, rr: 0.02, y: r.y, k }; };
ROWS.forEach((r, i) => PADS.push(rowPad(r, i === 3 ? 8 : 6)));
PADS.push(rowPad(QUAY, 8));
PADS.push({ ...LHP, y: LH.y, k: 5 });
PADS.push({ ...CHP, k: 5 });
PADS.push({ ...WP, k: 6 });
PADS.sort((a, b) => a.y - b.y);

const G = (x, z, cx, cz, sx, sz) => Math.exp(-((x - cx) ** 2) / (2 * sx * sx) - ((z - cz) ** 2) / (2 * sz * sz));
const smin = (a, b, k) => { const h = clamp(0.5 + (0.5 * (b - a)) / k, 0, 1); return lerp(b, a, h) - k * h * (1 - h); };
function sdPad(p, x, z) {
  const dx = x - p.cx, dz = z - p.cz, c = Math.cos(p.rot), s = Math.sin(p.rot);
  const qu = Math.abs(dx * c - dz * s) - (p.hu - p.rr), qv = Math.abs(dx * s + dz * c) - (p.hv - p.rr);
  return Math.hypot(Math.max(qu, 0), Math.max(qv, 0)) + Math.min(Math.max(qu, qv), 0) - p.rr;
}
// the untouched rock: a knoll in the west, a ridge behind the town, cliffs at the coast and an underwater skirt down to -0.45
function natural(x, z) {
  let d = 1e9; for (const [cx, cz, r] of COAST) d = smin(d, Math.hypot(x - cx, z - cz) - r, 0.08);
  d += (fbm(x * 6, 1.3, z * 6, 3) - 0.5) * 0.1 + (fbm(x * 24, 4.1, z * 24, 3) - 0.5) * 0.03;
  const di = -d;
  const E = 0.06 + 0.3 * G(x, z, -0.38, -0.16, 0.17, 0.14) + 0.15 * G(x, z, -0.02, -0.22, 0.24, 0.12) + 0.11 * G(x, z, 0.33, -0.15, 0.12, 0.1) + (fbm(x * 9, 2.7, z * 9, 4) - 0.5) * 0.07;
  const w = 0.022 + 0.09 * G(x, z, -0.05, 0.34, 0.22, 0.08);
  let h;
  if (di >= 0) { const t = Math.min(di / w, 1); h = E * (1 - (1 - t) ** 3); } else h = -0.45 * Math.min(-di / 0.16, 1) ** 0.6;
  if (h > 0) { // rock ledges: soft steps in the height with a wandering phase
    const s = 0.042, wq = (fbm(x * 14, 7.7, z * 14, 3) - 0.5) * 1.4, q = h / s + wq, fl = Math.floor(q);
    h = lerp(h, (fl + smooth(0.35, 0.95, q - fl) - wq) * s, 0.7);
  }
  return h;
}
// the final ground: natural rock, the harbour basin dug out, then the flat terraces cut in and filled up
function height(x, z) {
  let h = natural(x, z);
  const [u, v] = toUV(x, z), e = Math.hypot((u - BASIN.u) / BASIN.ru, (v - BASIN.v) / BASIN.rv);
  h = Math.min(h, -0.07 + 0.5 * Math.max(e - 1, 0));
  let pad = 1;
  for (const p of PADS) { const sd = sdPad(p, x, z); pad = Math.min(pad, sd); h = sd <= 0 ? p.y : Math.min(Math.max(h, p.y - p.k * sd), p.y + p.k * sd); }
  return { h, pad };
}

// ---------- geometry helpers ----------
const _q = new THREE.Quaternion(), _e = new THREE.Euler(), _s = new THREE.Vector3(), _p = new THREE.Vector3();
const M = (x = 0, y = 0, z = 0, ry = 0, rx = 0, rz = 0, sx = 1, sy = 1, sz = 1) => new THREE.Matrix4().compose(_p.set(x, y, z), _q.setFromEuler(_e.set(rx, ry, rz, 'YXZ')), _s.set(sx, sy, sz));
const mul = (a, b) => a.clone().multiply(b);

// merges every piece that shares a material into one mesh
function bucketer() {
  const map = new Map();
  return {
    put(mat, geo, m) {
      const g = geo.index ? geo.toNonIndexed() : geo.clone();
      for (const k of Object.keys(g.attributes)) if (k !== 'position' && k !== 'normal' && k !== 'uv') g.deleteAttribute(k);
      if (!g.attributes.uv) g.setAttribute('uv', new THREE.Float32BufferAttribute(new Float32Array(g.attributes.position.count * 2), 2));
      if (!g.attributes.normal) g.computeVertexNormals();
      if (m) g.applyMatrix4(m);
      g.clearGroups();
      if (!map.has(mat)) map.set(mat, []);
      map.get(mat).push(g);
    },
    flush(parent) {
      for (const [mat, list] of map) {
        const mesh = new THREE.Mesh(mergeGeometries(list), mat);
        mesh.castShadow = !mat.userData.noShadow; mesh.receiveShadow = true; parent.add(mesh);
      }
      map.clear();
    },
  };
}

export function build(T) {
  const R = rng(20261208), rr = (a, b) => a + (b - a) * R(), pick = (a) => a[Math.floor(R() * a.length)];
  const group = new THREE.Group(); group.name = 'island';
  const main = bucketer(), put = main.put;

  // ---------- UV helpers (tile units) ----------
  function boxT(w, h, d, tile = 0.03, off = true) {
    const g = new THREE.BoxGeometry(w, h, d), uv = g.attributes.uv, dims = [[d, h], [d, h], [w, d], [w, d], [w, h], [w, h]];
    for (let f = 0; f < 6; f++) { const ou = off ? R() : 0, ov = off ? R() : 0; for (let i = 0; i < 4; i++) { const k = f * 4 + i; uv.setXY(k, (uv.getX(k) * dims[f][0]) / tile + ou, (uv.getY(k) * dims[f][1]) / tile + ov); } }
    return g;
  }
  function cylT(rt, rb, h, seg, tile = 0.03, open = false, hseg = 1) {
    const g = new THREE.CylinderGeometry(rt, rb, h, seg, hseg, open), uv = g.attributes.uv, nSide = (seg + 1) * (hseg + 1);
    const ru = Math.max(1, Math.round((Math.PI * (rt + rb)) / tile)), rc = (2 * Math.max(rt, rb)) / tile;
    for (let i = 0; i < uv.count; i++) { if (i < nSide) uv.setXY(i, uv.getX(i) * ru, (uv.getY(i) * h) / tile); else uv.setXY(i, (uv.getX(i) - 0.5) * rc, (uv.getY(i) - 0.5) * rc); }
    return g;
  }
  function shapeT(shape, tile = 0.03) {
    const g = new THREE.ShapeGeometry(shape), uv = g.attributes.uv, ou = R(), ov = R();
    for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) / tile + ou, uv.getY(i) / tile + ov);
    return g;
  }
  function planeT(w, h, tile = 0.03) {
    const g = new THREE.PlaneGeometry(w, h), uv = g.attributes.uv, ou = R(), ov = R();
    for (let i = 0; i < uv.count; i++) uv.setXY(i, (uv.getX(i) * w) / tile + ou, (uv.getY(i) * h) / tile + ov);
    return g;
  }
  function latheT(pts, seg, tileU, tileV) {
    const g = new THREE.LatheGeometry(pts, seg), uv = g.attributes.uv;
    for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) * tileU, uv.getY(i) * tileV);
    return g;
  }
  // a quadrant of the 2 by 2 facade sheet; crop trims the top of the quadrant
  const QUAD = { TL: [0, 0.5], TR: [0.5, 0.5], BL: [0, 0], BR: [0.5, 0] };
  function quadGeo(w, h, q, crop = 0) {
    const g = new THREE.PlaneGeometry(w, h), uv = g.attributes.uv, [u0, v0] = QUAD[q], e = 0.004;
    for (let i = 0; i < uv.count; i++) uv.setXY(i, u0 + e + uv.getX(i) * (0.5 - 2 * e), v0 + e + uv.getY(i) * (0.5 - 2 * e - crop));
    return g;
  }

  // ---------- materials ----------
  const S = (name, o) => std(T, name, o);
  const mat = {
    stone: S('stonewall', { color: 0x8d95a3, roughness: 0.92 }),
    quoin: S('stonewall', { color: 0xb4b6b8, roughness: 0.9 }),
    wall: S('stonewall', { color: 0xa39d94, roughness: 0.92 }),
    cap: S('plaster', { color: 0x80858a, roughness: 0.9 }),
    cobble: S('cobble', { color: 0x9c9c9c, roughness: 0.72 }),
    crate: S('deckwood', { color: 0x9a8064, roughness: 0.85 }),
    tower: S('plaster', { color: 0xe4e2dc, roughness: 0.8 }),
    band: S('plaster', { color: 0xb8443a, roughness: 0.8 }),
    roofs: [S('roof', {}), S('roof', { color: 0xc4b8b0 }), S('roof', { color: 0x98a2ae }), S('roof', { color: 0xe0ae94 })],
    pot: S('roof', { color: 0xc8785a }),
    deck: S('deckwood', { roughness: 0.85 }),
    hull: S('hullwood', { roughness: 0.75 }),
    paint: S('paintwood', { roughness: 0.8 }),
    iron: S('iron', { color: 0x70747a, roughness: 0.5, metalness: 0.55 }),
    dark: S('iron', { color: 0x3c4648, roughness: 0.45, metalness: 0.6 }),
    dome: S('iron', { color: 0x9a3e30, roughness: 0.45, metalness: 0.45 }),
    rope: S('rope', { color: 0xd2b894, roughness: 0.95 }),
    sail: S('sail', { color: 0xb0704e, roughness: 0.9 }),
  };
  const net = S('rope', { color: 0xc8b090, roughness: 0.95, side: THREE.DoubleSide }); net.alphaMap = T.rope.map; net.alphaTest = 0.42;
  const facadeMats = [0xffffff, 0xf0e4d4, 0xd8e0ec, 0xe8e8e0].map((color) => S('facades', { color, roughness: 0.85, glow: 2.2 }));
  const glow = (c, i) => new THREE.MeshStandardMaterial({ color: 0x1c140c, emissive: c, emissiveIntensity: i, roughness: 0.5 });
  const lampGlass = glow(0xffc27a, 4), winGlow = glow(0xffbf6e, 3.2);
  const beadMats = [glow(0xffb04a, 2.6), glow(0xffd88a, 2.4), glow(0xff8840, 2.8)];
  const FLICKER = [...facadeMats, lampGlass, winGlow, ...beadMats].map((m, i) => ({ m, base: m.emissiveIntensity, i }));
  const animated = []; // { fn(t) }

  // ---------- terrain ----------
  const terrainMat = (() => {
    const m = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.9, metalness: 0 });
    const U = { tR: { value: T.rock.map }, tRN: { value: T.rock.normalMap }, tG: { value: T.grass.map }, tGN: { value: T.grass.normalMap } };
    m.onBeforeCompile = (sh) => {
      Object.assign(sh.uniforms, U);
      sh.vertexShader = 'varying vec3 vOP; varying vec3 vON; varying vec3 vAX; varying vec3 vAY; varying vec3 vAZ;\n' + sh.vertexShader.replace('#include <begin_vertex>',
        '#include <begin_vertex>\nvOP = position; vON = normal; vAX = normalMatrix * vec3(1.0, 0.0, 0.0); vAY = normalMatrix * vec3(0.0, 1.0, 0.0); vAZ = normalMatrix * vec3(0.0, 0.0, 1.0);');
      sh.fragmentShader = /* glsl */ `uniform sampler2D tR, tRN, tG, tGN; varying vec3 vOP; varying vec3 vON; varying vec3 vAX; varying vec3 vAY; varying vec3 vAZ;
        vec4 tri(sampler2D t, vec3 p, vec3 b) { return texture2D(t, p.zy) * b.x + texture2D(t, p.xz) * b.y + texture2D(t, p.xy) * b.z; }
        vec3 triN(sampler2D t, vec3 p, vec3 b, vec3 n) {
          vec3 tx = texture2D(t, p.zy).xyz * 2.0 - 1.0, ty = texture2D(t, p.xz).xyz * 2.0 - 1.0, tz = texture2D(t, p.xy).xyz * 2.0 - 1.0;
          tx = vec3(tx.xy + n.zy, abs(tx.z) * n.x); ty = vec3(ty.xy + n.xz, abs(ty.z) * n.y); tz = vec3(tz.xy + n.xy, abs(tz.z) * n.z);
          return normalize(tx.zyx * b.x + ty.xzy * b.y + tz.xyz * b.z);
        }
        float hsh(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
        float vn(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(hsh(i), hsh(i + vec2(1, 0)), f.x), mix(hsh(i + vec2(0, 1)), hsh(i + vec2(1, 1)), f.x), f.y); }
        ` + sh.fragmentShader
        .replace('#include <map_fragment>', /* glsl */ `
          vec3 nO = normalize(vON);
          vec3 bw = pow(abs(nO), vec3(4.0)); bw /= dot(bw, vec3(1.0));
          vec3 pR = vOP * 7.0, pG = vOP * 14.0;
          vec4 cR = tri(tR, pR, bw), cG = tri(tG, pG, bw);
          float lum = dot(cR.rgb, vec3(0.333));
          float nz = vn(vOP.xz * 45.0) * 0.6 + vn(vOP.xz * 140.0) * 0.4;
          float gW = smoothstep(0.6, 0.78, nO.y + (nz - 0.5) * 0.3 + (lum - 0.35) * 0.35) * smoothstep(0.008, 0.03, vOP.y);
          float wet = 1.0 - smoothstep(-0.004, 0.03, vOP.y);
          vec3 col = mix(cR.rgb * vec3(0.95, 0.98, 1.0), cG.rgb * vec3(0.9, 0.95, 0.85), gW) * mix(1.0, 0.5, wet);
          diffuseColor.rgb *= col;`)
        .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = mix(mix(roughness, 0.95, gW), 0.3, wet);')
        .replace('#include <normal_fragment_maps>', /* glsl */ `
          vec3 nP = normalize(mix(triN(tRN, pR, bw, nO), triN(tGN, pG, bw, nO), gW * 0.7));
          normal = normalize(vAX * nP.x + vAY * nP.y + vAZ * nP.z);`);
    };
    return m;
  })();

  {
    const X0 = -0.74, X1 = 0.74, Z0 = -0.5, Z1 = 0.6, SP = 0.004;
    const nx = Math.round((X1 - X0) / SP) + 1, nz = Math.round((Z1 - Z0) / SP) + 1, N = nx * nz;
    const H = new Float32Array(N), P = new Float32Array(N);
    for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) {
      const x = X0 + i * SP, z = Z0 + j * SP, r = height(x, z), edge = Math.min(i, j, nx - 1 - i, nz - 1 - j) * SP;
      H[j * nx + i] = lerp(-0.45, r.h, smooth(0, 0.05, edge)); P[j * nx + i] = r.pad;
    }
    const blur = (src, r) => {
      const tmp = new Float32Array(N), out = new Float32Array(N), n = 2 * r + 1;
      for (let j = 0; j < nz; j++) { const o = j * nx; let s = 0; for (let i = -r; i <= r; i++) s += src[o + clamp(i, 0, nx - 1)]; for (let i = 0; i < nx; i++) { tmp[o + i] = s / n; s += src[o + Math.min(i + r + 1, nx - 1)] - src[o + Math.max(i - r, 0)]; } }
      for (let i = 0; i < nx; i++) { let s = 0; for (let j = -r; j <= r; j++) s += tmp[clamp(j, 0, nz - 1) * nx + i]; for (let j = 0; j < nz; j++) { out[j * nx + i] = s / n; s += tmp[Math.min(j + r + 1, nz - 1) * nx + i] - tmp[Math.max(j - r, 0) * nx + i]; } }
      return out;
    };
    const B1 = blur(H, 2), B2 = blur(H, 7);
    const pos = new Float32Array(N * 3), col = new Float32Array(N * 3);
    for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) {
      const k = j * nx + i, x = X0 + i * SP, z = Z0 + j * SP, h = H[k];
      const gx = (H[j * nx + Math.min(i + 1, nx - 1)] - H[j * nx + Math.max(i - 1, 0)]) / (2 * SP), gz = (H[Math.min(j + 1, nz - 1) * nx + i] - H[Math.max(j - 1, 0) * nx + i]) / (2 * SP);
      const slope = Math.hypot(gx, gz), free = smooth(0.003, 0.02, P[k]);
      const jit = 0.011 * smooth(0.7, 2.5, slope) * free;
      const jx = (noise3(x * 55, h * 55, z * 55) - 0.5) * 2 * jit, jz = (noise3(x * 55 + 31, h * 55 + 17, z * 55 + 7) - 0.5) * 2 * jit;
      const jy = (noise3(x * 90 + 3, h * 90, z * 90) - 0.5) * 0.006 * smooth(0.4, 2, slope) * free;
      pos[k * 3] = x + jx; pos[k * 3 + 1] = h + jy; pos[k * 3 + 2] = z + jz;
      const cav = clamp(1 - (B1[k] - h) * 18 - (B2[k] - h) * 3.5, 0.42, 1.12), li = fbm(x * 9, 0.5, z * 9, 3);
      col[k * 3] = cav * lerp(0.9, 1.1, li); col[k * 3 + 1] = cav * lerp(0.97, 1.03, li); col[k * 3 + 2] = cav * lerp(1.06, 0.86, li);
    }
    const idx = [];
    for (let j = 0; j < nz - 1; j++) for (let i = 0; i < nx - 1; i++) {
      const a = j * nx + i, b = a + 1, c = a + nx, d = c + 1;
      if (Math.max(H[a], H[b], H[c], H[d]) < -0.44) continue;
      idx.push(a, c, b, b, c, d);
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('color', new THREE.BufferAttribute(col, 3)); g.setIndex(idx); g.computeVertexNormals();
    const mesh = new THREE.Mesh(g, terrainMat); mesh.castShadow = mesh.receiveShadow = true; mesh.name = 'terrain'; group.add(mesh);
  }
  const ground = (x, z) => height(x, z).h;

  // ---------- boulders and sea stacks (same rock material as the terrain) ----------
  const rocks = [];
  function boulder(x, y, z, r, sy = 0.8, sx = 1, ry = R() * TAU) {
    let g = new THREE.IcosahedronGeometry(1, 4); g.deleteAttribute('normal'); g.deleteAttribute('uv'); g = mergeVertices(g);
    const p = g.attributes.position, o = R() * 100, c = new Float32Array(p.count * 3);
    for (let i = 0; i < p.count; i++) {
      const v = V3(p.getX(i), p.getY(i), p.getZ(i));
      const n = fbm(v.x * 1.6 + o, v.y * 1.6, v.z * 1.6, 4), cr = Math.abs(noise3(v.x * 4 + o, v.y * 4, v.z * 4) - 0.5);
      v.multiplyScalar(0.72 + n * 0.55 - cr * 0.18);
      v.y = lerp(v.y, Math.round(v.y * 4) / 4, 0.35);
      p.setXYZ(i, v.x * r * sx, v.y * r * sy, v.z * r);
      const a = clamp(0.62 + v.y * 0.45, 0.45, 1.05); c[i * 3] = c[i * 3 + 1] = c[i * 3 + 2] = a;
    }
    g.setAttribute('color', new THREE.BufferAttribute(c, 3));
    g.applyMatrix4(M(x, y, z, ry, (R() - 0.5) * 0.3, (R() - 0.5) * 0.3)); g.computeVertexNormals();
    rocks.push(g);
  }

  // ---------- houses ----------
  const chimneys = [];
  // window and door positions inside each facade quadrant, in quadrant units with y from the top
  const DETAIL = {
    TL: { sills: [[0.09, 0.26, 0.71], [0.74, 0.9, 0.71]], door: [0.37, 0.63] },
    TR: { sills: [[0.2, 0.4, 0.71], [0.6, 0.79, 0.71]] },
    BL: { sills: [[0.16, 0.44, 0.705]] },
    BR: { sills: [[0.08, 0.24, 0.735], [0.77, 0.92, 0.735]], door: [0.33, 0.68], lantern: [0.81, 0.3] },
  };
  function house(o) {
    const B = M(o.x, o.y, o.z, o.rot), L = (m) => mul(B, m);
    const { w, d, hs } = o, Hh = o.floors * hs, a = o.pitch, ridge = Hh + (d / 2) * Math.tan(a), roof = o.roof;
    put(mat.stone, boxT(w + 0.005, 0.03, d + 0.005, 0.03), L(M(0, -0.0135, 0)));
    // facade quadrants on a wall: F0 sits at the wall's bottom centre, facing out along its local +z
    const face = (floors, F0, width, back) => floors.forEach((list, f) => list.forEach((q, i) => {
      const qw = width / list.length, F = mul(F0, M(-width / 2 + qw * (i + 0.5), hs * f, 0));
      put(o.fm, quadGeo(qw, hs, q), mul(F, M(0, hs / 2, 0)));
      const D = DETAIL[q];
      for (const [x0, x1, yy] of D.sills) put(mat.cap, boxT((x1 - x0) * qw + 0.002, 0.0013, 0.0028, 0.02), mul(F, M(((x0 + x1) / 2 - 0.5) * qw, (1 - yy) * hs, 0.0012)));
      if (D.door && f === 0) put(mat.cap, boxT((D.door[1] - D.door[0]) * qw + 0.004, 0.0024, 0.006, 0.02), mul(F, M(((D.door[0] + D.door[1]) / 2 - 0.5) * qw, 0.0004, 0.003)));
      if (D.lantern && f === 0 && !back) {
        const lx = (D.lantern[0] - 0.5) * qw, ly = (1 - D.lantern[1]) * hs;
        put(mat.dark, boxT(0.0008, 0.0008, 0.006, 0.02), mul(F, M(lx, ly + 0.0055, 0.003)));
        put(lampGlass, boxT(0.0036, 0.005, 0.0036, 0.02), mul(F, M(lx, ly, 0.0055)));
        put(mat.dark, new THREE.ConeGeometry(0.0032, 0.0026, 4), mul(F, M(lx, ly + 0.0038, 0.0055, Math.PI / 4)));
      }
    }));
    const eaveWall = (s) => put(mat.stone, planeT(w, Hh + 0.004, 0.028), L(M(0, Hh / 2 - 0.002, s * (d / 2), s > 0 ? 0 : Math.PI)));
    if (o.gf) { face(o.front, L(M(w / 2 + 0.0004, 0, 0, Math.PI / 2)), d, false); face(o.back, L(M(-w / 2 - 0.0004, 0, 0, -Math.PI / 2)), d, true); eaveWall(1); eaveWall(-1); }
    else if (o.plain) { eaveWall(1); eaveWall(-1); }
    else { face(o.front, L(M(0, 0, d / 2 + 0.0004)), w, false); face(o.back, L(M(0, 0, -d / 2 - 0.0004, Math.PI)), w, true); }
    // stone gable ends
    const gs = new THREE.Shape([V2(-d / 2, -0.004), V2(d / 2, -0.004), V2(d / 2, Hh), V2(0, ridge), V2(-d / 2, Hh)]);
    put(mat.stone, shapeT(gs, 0.028), L(M(-w / 2, 0, 0, -Math.PI / 2)));
    put(mat.stone, shapeT(gs, 0.028), L(M(w / 2, 0, 0, Math.PI / 2)));
    for (const sx of [-1, 1]) for (const sz of [-1, 1]) put(mat.quoin, boxT(0.0036, Hh + 0.004, 0.0036, 0.025), L(M(sx * w / 2, Hh / 2 - 0.002, sz * d / 2)));
    // roof
    const ov = 0.005, t = 0.0032, sl = d / 2 / Math.cos(a) + ov, Lr = w + 2 * ov + 0.002;
    for (const s of [1, -1]) {
      const l = sl / 2;
      put(roof, boxT(Lr, t, sl, 0.034), L(M(0, ridge - l * Math.sin(a) + (t / 2) * Math.cos(a), s * (l * Math.cos(a) + (t / 2) * Math.sin(a)), 0, s * a)));
    }
    put(roof, boxT(Lr + 0.001, 0.0042, 0.0042, 0.02), L(M(0, ridge + t * 0.9, 0, 0, Math.PI / 4)));
    // chimney
    if (o.chim) {
      const cx = o.chim * (w / 2 - 0.011), cz = -d * 0.14, top = ridge + 0.011, ch = top - Hh + 0.002;
      put(mat.stone, boxT(0.011, ch, 0.011, 0.028), L(M(cx, Hh + ch / 2 - 0.002, cz)));
      put(mat.cap, boxT(0.0135, 0.0022, 0.0135, 0.02), L(M(cx, top + 0.0011, cz)));
      for (const px of [-0.0028, 0.0028]) put(mat.pot, cylT(0.0016, 0.0019, 0.0045, 8, 0.02), L(M(cx + px, top + 0.0045, cz)));
      if (o.smoke) chimneys.push(V3(cx, top + 0.007, cz).applyMatrix4(B));
    }
    return { B, front: o.gf ? (fx, fy) => V3(w / 2 + 0.002, fy, -fx).applyMatrix4(B) : (fx, fy) => V3(fx, fy, d / 2 + 0.002).applyMatrix4(B), H: Hh, ridge };
  }
  const FRONT_G = ['TL', 'TL', 'TL', 'BL', 'BR'], FRONT_U = ['TR', 'TR', 'BL'];
  function rowHouse(ri, u0, w, extra = {}) {
    const row = ROWS[ri], gf = extra.gf ?? (w < 0.062 && R() < 0.3), clear = ri === 0 ? 0.008 : 0.014;
    const d = gf ? rr(0.054, 0.06) : rr(0.042, 0.05), v = row.v0 + clear + d / 2 + R() * 0.004, uc = u0 + w / 2;
    const [x, z] = town(uc, v), floors = extra.floors ?? (R() < 0.45 ? 2 : 1), n = !gf && w > 0.078 ? 2 : 1;
    const front = [], back = [];
    for (let f = 0; f < floors; f++) {
      const fr = [], bk = [];
      for (let i = 0; i < n; i++) { fr.push(f === 0 ? (i === 0 ? pick(FRONT_G) : pick(['BL', 'TL'])) : pick(FRONT_U)); bk.push(pick(['BL', 'TR', 'TL'])); }
      front.push(fr); back.push(bk);
    }
    // a gable-fronted house turns its ridge to run downhill, so its frontage is the house's depth
    const dims = gf ? { w: d, d: w, rot: TH - Math.PI / 2 + (R() - 0.5) * 0.06, pitch: rad(rr(42, 50)) } : { w, d, rot: TH + (R() - 0.5) * 0.06, pitch: rad(rr(34, 44)) };
    const h = house({ x, z, y: row.y, hs: 0.045, floors, roof: pick(mat.roofs), fm: pick(facadeMats), front, back, chim: R() < 0.8 ? (R() < 0.5 ? -1 : 1) : 0, smoke: R() < 0.6, gf, ...dims, ...extra });
    return { ...h, u: uc, w, v, d, ri };
  }
  // ---------- town ----------
  const houses = [];
  const gapsFor = (ri) => STAIRS.filter(([r]) => r === ri - 1).map(([, u]) => u);
  function fillRow(ri, ua, ub, extraGaps = []) {
    const gaps = [...gapsFor(ri).map((u) => [u - 0.017, u + 0.017]), ...extraGaps].sort((a, b) => a[0] - b[0]);
    let u = ua;
    for (;;) {
      let w = R() < 0.22 ? rr(0.084, 0.095) : rr(0.05, 0.07);
      for (const [g0, g1] of gaps) if (u < g1 && u + w > g0) u = g1 + 0.002;
      if (u + w > ub) { w = ub - u; if (w < 0.046) break; }
      houses.push(rowHouse(ri, u, w));
      u += w + (R() < 0.35 ? rr(0.008, 0.016) : rr(0.002, 0.005));
    }
  }
  fillRow(0, -0.155, 0.078);
  fillRow(1, -0.195, 0.176);
  fillRow(2, -0.257, 0.256, [[0.02, 0.075]]);
  fillRow(3, -0.205, 0.245);
  const tavern = rowHouse(3, 0.252, 0.1, { floors: 2, front: [['BL', 'BR'], ['TR', 'TR']], back: [['BL', 'TL'], ['TR', 'BL']], chim: 1, smoke: true, roof: mat.roofs[0], fm: facadeMats[0], rot: TH });
  houses.push(tavern);
  // the keeper's cottage beside the lighthouse
  const [kx, kz] = padXZ(LHP, 0.035, 0.052);
  house({ x: kx, z: kz, y: LH.y, rot: LHP.rot, w: 0.056, d: 0.042, hs: 0.045, floors: 1, pitch: rad(40), roof: mat.roofs[2], fm: facadeMats[3], front: [['TL']], back: [['BL']], chim: -1, smoke: true });

  // the chapel: a stone nave with tall lit windows, a bell tower with a spire, and a little churchyard
  {
    const B = M(CHP.cx + 0.008, CHP.y, CHP.cz, CHP.rot), L = (m) => mul(B, m), w = 0.074, d = 0.042, Hh = 0.05;
    house({ x: CHP.cx + 0.008, z: CHP.cz, y: CHP.y, rot: CHP.rot, w, d, hs: Hh, floors: 1, pitch: rad(52), roof: mat.roofs[2], fm: facadeMats[0], front: [], back: [], plain: true, chim: 0 });
    for (const sz of [-1, 1]) for (const x of [-0.012, 0.008, 0.028]) {
      const W = L(M(x, 0.027, sz * (d / 2 + 0.0006), sz > 0 ? 0 : Math.PI));
      put(mat.cap, boxT(0.0085, 0.021, 0.0016, 0.02), W);
      put(winGlow, boxT(0.0055, 0.017, 0.0018, 0.02), W);
      put(mat.cap, new THREE.CylinderGeometry(0.00425, 0.00425, 0.0016, 10, 1, false, -Math.PI / 2, Math.PI).rotateX(Math.PI / 2), mul(W, M(0, 0.0105, 0)));
      put(winGlow, new THREE.CylinderGeometry(0.00275, 0.00275, 0.0018, 10, 1, false, -Math.PI / 2, Math.PI).rotateX(Math.PI / 2), mul(W, M(0, 0.0085, 0.0001)));
      put(mat.dark, boxT(0.0006, 0.019, 0.002, 0.02), mul(W, M(0, 0.001, 0)));
    }
    // tower at the west end, facing the town
    const tx = -w / 2 - 0.009, ts = 0.026, th = 0.088;
    put(mat.stone, boxT(ts, th + 0.03, ts, 0.028), L(M(tx, (th - 0.03) / 2, 0)));
    for (const sx of [-1, 1]) for (const sz of [-1, 1]) put(mat.quoin, boxT(0.0036, th + 0.004, 0.0036, 0.025), L(M(tx + sx * ts / 2, th / 2 - 0.002, sz * ts / 2)));
    put(mat.cap, boxT(ts + 0.004, 0.003, ts + 0.004, 0.02), L(M(tx, th + 0.0015, 0)));
    put(mat.cap, boxT(ts + 0.003, 0.0025, ts + 0.003, 0.02), L(M(tx, th - 0.024, 0)));
    for (let i = 0; i < 4; i++) {
      const a = (i * Math.PI) / 2, F = mul(L(M(tx, 0, 0, a)), M(0, 0, ts / 2 + 0.0005));
      put(mat.dark, boxT(0.009, 0.014, 0.0012, 0.02), mul(F, M(0, th - 0.012, 0)));
      put(mat.dark, new THREE.CylinderGeometry(0.0045, 0.0045, 0.0012, 10, 1, false, -Math.PI / 2, Math.PI).rotateX(Math.PI / 2), mul(F, M(0, th - 0.005, 0)));
    }
    put(mat.dark, cylT(0.0035, 0.0045, 0.006, 10, 0.02), L(M(tx, th - 0.012, 0)));
    put(mat.roofs[2], new THREE.ConeGeometry(ts * 0.78, 0.05, 4, 1).rotateY(Math.PI / 4), L(M(tx, th + 0.028, 0)));
    put(mat.dark, boxT(0.0009, 0.012, 0.0009, 0.02), L(M(tx, th + 0.058, 0)));
    put(mat.dark, boxT(0.006, 0.0009, 0.0009, 0.02), L(M(tx, th + 0.06, 0)));
    // door and a round window on the tower's town side
    const F = mul(L(M(tx, 0, 0, -Math.PI / 2)), M(0, 0, ts / 2 + 0.0006));
    put(mat.cap, boxT(0.013, 0.022, 0.0016, 0.02), mul(F, M(0, 0.011, 0)));
    put(mat.hull, boxT(0.009, 0.018, 0.002, 0.02), mul(F, M(0, 0.009, 0)));
    put(mat.cap, new THREE.TorusGeometry(0.0042, 0.0011, 6, 16), mul(F, M(0, 0.038, 0)));
    put(winGlow, new THREE.CircleGeometry(0.0034, 16), mul(F, M(0, 0.038, 0.0003)));
    put(mat.cap, boxT(0.016, 0.002, 0.008, 0.02), mul(F, M(0, 0.001, 0.003)));
    // gravestones
    for (let i = 0; i < 9; i++) {
      const [x, z] = padXZ(CHP, rr(0.005, 0.055), (R() < 0.5 ? -1 : 1) * rr(0.03, 0.04));
      const gs = new THREE.Shape([V2(-0.0022, 0), V2(0.0022, 0), V2(0.0022, 0.005), V2(0, 0.0068), V2(-0.0022, 0.005)]);
      put(mat.cap, new THREE.ExtrudeGeometry(gs, { depth: 0.0011, bevelEnabled: false }), M(x, CHP.y - 0.001, z, CHP.rot + (R() - 0.5) * 0.4, (R() - 0.5) * 0.25));
    }
  }
  // the west hamlet: two cottages, a garden wall and a washing line
  {
    let [x, z] = padXZ(WP, -0.03, -0.01);
    house({ x, z, y: WP.y, rot: WP.rot, w: 0.058, d: 0.044, hs: 0.045, floors: 1, pitch: rad(40), roof: mat.roofs[3], fm: facadeMats[1], front: [['TL']], back: [['BL']], chim: 1, smoke: true });
    [x, z] = padXZ(WP, 0.04, -0.006);
    house({ x, z, y: WP.y, rot: WP.rot - Math.PI / 2, w: 0.058, d: 0.048, hs: 0.045, floors: 2, pitch: rad(46), roof: mat.roofs[0], fm: facadeMats[2], front: [['TL'], ['BL']], back: [['BL'], ['TR']], chim: -1, smoke: true, gf: true });
  }
  // walls along the front of each terrace: a retaining wall with a parapet, broken where a stair goes down
  const wallSeg = (x0, z0, x1, z1, yb, yt, th, m = mat.wall, capM = mat.cap) => {
    const len = Math.hypot(x1 - x0, z1 - z0), ang = Math.atan2(-(z1 - z0), x1 - x0), cx = (x0 + x1) / 2, cz = (z0 + z1) / 2;
    put(m, boxT(len, yt - yb, th, 0.03), M(cx, (yb + yt) / 2, cz, ang));
    if (capM) put(capM, boxT(len + 0.002, 0.0022, th + 0.0024, 0.025), M(cx, yt + 0.0011, cz, ang));
  };
  const townWall = (ua, ub, v, yb, yt, th) => { const [x0, z0] = town(ua, v), [x1, z1] = town(ub, v); wallSeg(x0, z0, x1, z1, yb, yt, th); };
  const parapetPosts = [];
  for (let r = 0; r < 3; r++) {
    const ru = ROWS[r], rl = ROWS[r + 1], cuts = STAIRS.filter(([sr]) => sr === r).map(([, u]) => u).sort((a, b) => a - b);
    let ua = ru.u0 + 0.008;
    for (const c of [...cuts, ru.u1 - 0.008 + 0.0115]) {
      const ub = c - 0.0115;
      if (ub - ua > 0.004) {
        townWall(ua, ub, ru.v1 + 0.004, rl.y - 0.05, ru.y, 0.015);
        townWall(ua, ub, ru.v1 + 0.0075, ru.y, ru.y + 0.008, 0.007);
        for (let u = ua + 0.03; u < ub - 0.02; u += 0.085) parapetPosts.push({ r, u, x: town(u, ru.v1 + 0.0075), y: ru.y + 0.0102 });
      }
      ua = c + 0.0115;
    }
  }
  // the low wall at the front of the harbour row (west of the quay) and the quay face
  townWall(ROWS[3].u0 + 0.01, QUAY.u0 + 0.01, ROWS[3].v1 + 0.004, -0.04, 0.045, 0.014);
  townWall(ROWS[3].u0 + 0.01, QUAY.u0 - 0.006, ROWS[3].v1 + 0.0075, 0.045, 0.051, 0.007);
  townWall(QUAY.u0 - 0.008, QUAY.u1 - 0.004, QUAY.v1 + 0.006, -0.1, 0.045, 0.016);
  { const [x0, z0] = town(QUAY.u1 + 0.004, QUAY.v1 + 0.012), [x1, z1] = town(QUAY.u1 + 0.004, ROWS[3].v0 + 0.06); wallSeg(x0, z0, x1, z1, -0.1, 0.045, 0.016); }
  { const [x0, z0] = town(QUAY.u0 - 0.004, ROWS[3].v1 + 0.004), [x1, z1] = town(QUAY.u0 - 0.004, QUAY.v1 + 0.012); wallSeg(x0, z0, x1, z1, -0.06, 0.045, 0.012); }
  // stone faced cuttings behind the rows wherever the natural rock stands above the row
  for (let r = 0; r < 4; r++) {
    const row = ROWS[r], up = ROWS[r - 1];
    for (let u = row.u0 + 0.015; u < row.u1 - 0.015; u += 0.02) {
      if (up && u > up.u0 && u < up.u1) continue;
      const [sx, sz] = town(u + 0.01, row.v0 - 0.03), hn = ground(sx, sz);
      if (hn < row.y + 0.012) continue;
      const [x0, z0] = town(u, row.v0 + 0.002), [x1, z1] = town(u + 0.0205, row.v0 + 0.002);
      wallSeg(x0, z0, x1, z1, row.y - 0.03, Math.min(hn, row.y + 0.09), 0.012, mat.wall, mat.cap);
    }
  }

  // cobbled lanes along the front of each row, alleys between the houses and the quay
  const pave = (ua, ub, va, vb, y) => { if (ub - ua < 0.003 || vb - va < 0.003) return; const [x, z] = town((ua + ub) / 2, (va + vb) / 2); put(mat.cobble, boxT(ub - ua, 0.004, vb - va, 0.036), M(x, y - 0.0005, z, TH)); };
  for (let r = 0; r < 4; r++) {
    const row = ROWS[r], hs = houses.filter((h) => h.ri === r).sort((a, b) => a.u - b.u);
    const laneV = row.v0 + (r === 0 ? 0.008 : 0.014) + 0.05;
    pave(row.u0 + 0.012, row.u1 - 0.012, laneV, row.v1 - (r < 3 ? 0.003 : 0.0), row.y);
    for (let i = 0; i <= hs.length; i++) {
      const a = i ? hs[i - 1].u + hs[i - 1].w / 2 : row.u0 + 0.014, b = i < hs.length ? hs[i].u - hs[i].w / 2 : row.u1 - 0.014;
      pave(a + 0.0015, b - 0.0015, row.v0 + (r === 0 ? 0.006 : 0.013), laneV + 0.001, row.y);
    }
  }
  pave(QUAY.u0 - 0.002, QUAY.u1 - 0.006, ROWS[3].v1 - 0.002, QUAY.v1 + 0.004, QUAY.y);

  // stairs: solid stone steps from (x0,z0,y0) to (x1,z1,y1)
  function stairs(x0, z0, y0, x1, z1, y1, width, yb, sides = true) {
    const len = Math.hypot(x1 - x0, z1 - z0), n = Math.max(2, Math.ceil(Math.abs(y1 - y0) / 0.0075), Math.ceil(len / 0.0095)), ang = Math.atan2(-(z1 - z0), x1 - x0);
    const lo = y0 < y1 ? [x0, z0, y0] : [x1, z1, y1], hi = y0 < y1 ? [x1, z1, y1] : [x0, z0, y0], run = len / n;
    for (let k = 0; k < n; k++) {
      const f = (k + 0.5) / n, x = lerp(lo[0], hi[0], f), z = lerp(lo[1], hi[1], f), top = lo[2] + ((hi[2] - lo[2]) * (k + 1)) / n;
      put(mat.cap, boxT(run + 0.0012, top - yb, width, 0.022), M(x, (top + yb) / 2, z, ang));
      if (sides) for (const s of [-1, 1]) put(mat.wall, boxT(run + 0.0004, top + 0.007 - yb, 0.003, 0.03), mul(M(x, (top + 0.007 + yb) / 2, z, ang), M(0, 0, s * (width / 2 + 0.0015))));
    }
  }
  for (const [r, u] of STAIRS) {
    const ru = ROWS[r], rl = ROWS[r + 1], [x0, z0] = town(u, ru.v1 - 0.002), [x1, z1] = town(u, ru.v1 + 0.058);
    stairs(x0, z0, ru.y, x1, z1, rl.y, 0.02, rl.y - 0.02, false);
  }
  // stepped paths up from the town to the lighthouse yard and to the chapel yard
  function climb(x0, z0, y0, pad, y1, yb) {
    let x1 = x0, z1 = z0; const dx = pad.cx - x0, dz = pad.cz - z0, dl = Math.hypot(dx, dz);
    for (let s = 0; s < dl; s += 0.002) { x1 = x0 + (dx * s) / dl; z1 = z0 + (dz * s) / dl; if (sdPad(pad, x1, z1) < -0.006) break; }
    stairs(x0, z0, y0, x1, z1, y1, 0.02, yb);
  }
  climb(...town(ROWS[0].u0 + 0.018, -0.19), ROWS[0].y, LHP, LH.y, 0.15);
  climb(...town(ROWS[1].u1 - 0.016, -0.085), ROWS[1].y, CHP, CHP.y, 0.12);

  // ---------- lamps, lantern strings and small things ----------
  function lampPost(x, y, z, h = 0.03) {
    put(mat.dark, cylT(0.0022, 0.0026, 0.004, 8, 0.02), M(x, y + 0.002, z));
    put(mat.dark, cylT(0.0007, 0.001, h, 6, 0.02), M(x, y + h / 2, z));
    const ly = y + h + 0.0032;
    put(lampGlass, boxT(0.0042, 0.0058, 0.0042, 0.02), M(x, ly, z));
    for (const sx of [-1, 1]) for (const sz of [-1, 1]) put(mat.dark, boxT(0.0006, 0.006, 0.0006, 0.02), M(x + sx * 0.0021, ly, z + sz * 0.0021));
    put(mat.dark, new THREE.ConeGeometry(0.0039, 0.003, 4), M(x, ly + 0.0044, z, Math.PI / 4));
    put(mat.dark, boxT(0.0048, 0.0008, 0.0048, 0.02), M(x, ly - 0.0032, z));
    return V3(x, ly, z);
  }
  const lamps = [];
  for (const p of parapetPosts) lamps.push({ ...p, pos: lampPost(p.x[0], p.y, p.x[1], 0.026) });

  const strings = [];
  function lanternString(A, B, n, sag = 0.008) {
    const g = new THREE.Group(), bk = bucketer(), dir = B.clone().sub(A), len = dir.length();
    const q = new THREE.Quaternion().setFromUnitVectors(V3(1, 0, 0), dir.clone().normalize()), qi = q.clone().invert();
    const pts = []; for (let i = 0; i <= 16; i++) { const s = i / 16; pts.push(dir.clone().multiplyScalar(s).add(V3(0, -sag * 4 * s * (1 - s), 0)).applyQuaternion(qi)); }
    bk.put(mat.dark, new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 24, 0.00028, 3));
    for (let i = 1; i <= n; i++) {
      const s = i / (n + 1), p = dir.clone().multiplyScalar(s).add(V3(0, -sag * 4 * s * (1 - s) - 0.0022, 0));
      const gg = R() < 0.5 ? new THREE.SphereGeometry(0.0017, 8, 6) : new THREE.CylinderGeometry(0.0015, 0.0015, 0.003, 8);
      // lanterns hang straight down in world space, so place them before undoing the string's turn
      bk.put(pick(beadMats), gg, mul(new THREE.Matrix4().makeRotationFromQuaternion(qi), M(p.x, p.y, p.z)));
    }
    bk.flush(g);
    g.position.copy(A); g.quaternion.copy(q); group.add(g);
    strings.push({ g, q, ph: R() * TAU, k: 2 + Math.floor(R() * 3), amp: 0.08 + 0.1 * R() });
  }
  // strings from the eaves of each house across the lane to the parapet lamp posts
  for (const p of lamps) {
    const row = houses.filter((h) => h.ri === p.r);
    for (const side of [-1, 1]) {
      const h = row.filter((hh) => Math.sign(hh.u - p.u) === side && Math.abs(hh.u - p.u) < 0.11).sort((a, b) => Math.abs(a.u - p.u) - Math.abs(b.u - p.u))[0];
      if (!h) continue;
      const A = h.front(-side * h.w * 0.32, h.H - 0.004), B = p.pos.clone().add(V3(0, 0.004, 0));
      lanternString(A, B, 5 + Math.floor(R() * 3), 0.006 + R() * 0.004);
    }
  }
  // the harbour row: lamps along the quay edge, strings from the house fronts
  const quayLamps = [];
  for (const u of [0.07, 0.15, 0.27, 0.34]) { const [x, z] = town(u, QUAY.v1 - 0.006); quayLamps.push(lampPost(x, QUAY.y, z, 0.03)); }
  { const [x, z] = town(-0.1, ROWS[3].v1 - 0.006); quayLamps.push(lampPost(x, ROWS[3].y, z, 0.028)); }
  for (const h of houses.filter((hh) => hh.ri === 3)) {
    const q = quayLamps.slice().sort((a, b) => a.distanceTo(h.front(0, 0)) - b.distanceTo(h.front(0, 0)))[0];
    if (q.distanceTo(h.front(0, 0)) < 0.16) lanternString(h.front(h.w * 0.3, h.H - 0.004), q.clone().add(V3(0, 0.004, 0)), 6, 0.01);
  }

  // washing on a line between two posts by the west hamlet
  {
    const cloth = [0xf0ece0, 0x6f8fc0, 0xc0604c, 0xd8c890, 0xf0ece0].map((c) => S('sail', { color: c, roughness: 0.95, side: THREE.DoubleSide }));
    const [ax, az] = padXZ(WP, -0.055, 0.03), [bx, bz] = padXZ(WP, 0.012, 0.034);
    for (const [px, pz] of [[ax, az], [bx, bz]]) put(mat.hull, cylT(0.0008, 0.001, 0.026, 6, 0.02), M(px, WP.y + 0.013, pz));
    const A = V3(ax, WP.y + 0.025, az), B = V3(bx, WP.y + 0.025, bz), g = new THREE.Group(), bk = bucketer(), dir = B.clone().sub(A);
    const q = new THREE.Quaternion().setFromUnitVectors(V3(1, 0, 0), dir.clone().normalize()), qi = q.clone().invert(), Q = new THREE.Matrix4().makeRotationFromQuaternion(qi);
    const pts = []; for (let i = 0; i <= 12; i++) { const t = i / 12; pts.push(dir.clone().multiplyScalar(t).add(V3(0, -0.012 * t * (1 - t), 0)).applyQuaternion(qi)); }
    bk.put(mat.dark, new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 16, 0.00025, 3));
    const ang = Math.atan2(-dir.z, dir.x);
    for (let i = 0; i < 5; i++) {
      const t = (i + 1) / 6, cw = rr(0.006, 0.009), ch = rr(0.007, 0.011), p = dir.clone().multiplyScalar(t).add(V3(0, -0.012 * t * (1 - t) - ch / 2 + 0.0004, 0));
      const pg = new THREE.PlaneGeometry(cw, ch, 3, 3), pp = pg.attributes.position;
      for (let k = 0; k < pp.count; k++) pp.setZ(k, 0.0006 * Math.sin(pp.getX(k) * 900 + i));
      pg.computeVertexNormals();
      bk.put(cloth[i], pg, mul(Q, M(p.x, p.y, p.z, ang)));
    }
    bk.flush(g); g.position.copy(A); g.quaternion.copy(q); group.add(g);
    strings.push({ g, q, ph: R() * TAU, k: 4, amp: 0.3 });
  }

  // barrels, crates, lobster pots and coiled rope
  function barrel(x, y, z, s = 1, lying = false) {
    const h = 0.011 * s, r = 0.0042 * s, pts = [];
    for (let i = 0; i <= 8; i++) { const t = i / 8; pts.push(V2(r * (0.86 + 0.14 * Math.sin(Math.PI * t)), t * h)); }
    const g = latheT(pts, 12, 2, 0.5), uv = g.attributes.uv;
    for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getY(i), uv.getX(i));
    const Bm = lying ? mul(M(x, y + r, z, R() * TAU), M(0, 0, -h / 2, 0, Math.PI / 2)) : M(x, y, z, R() * TAU);
    put(mat.hull, g, Bm);
    put(mat.hull, new THREE.CircleGeometry(r * 0.88, 12).rotateX(-Math.PI / 2), mul(Bm, M(0, h - 0.0002, 0)));
    for (const t of [0.15, 0.85]) put(mat.iron, new THREE.TorusGeometry(r * (0.88 + 0.14 * Math.sin(Math.PI * t)) + 0.0002, 0.00035, 4, 14).rotateX(Math.PI / 2), mul(Bm, M(0, t * h, 0)));
  }
  const crate = (x, y, z, s = 0.009, ry = R() * TAU) => { put(mat.crate, boxT(s, s * 0.8, s, 0.02), M(x, y + s * 0.4, z, ry)); for (const t of [-1, 1]) put(mat.hull, boxT(s + 0.0006, 0.0012, s + 0.0006, 0.02), M(x, y + s * 0.4 + t * s * 0.3, z, ry)); };
  function lobsterPot(x, y, z, ry) {
    put(net, new THREE.CylinderGeometry(0.004, 0.004, 0.011, 10, 1, true, 0, Math.PI).rotateZ(Math.PI / 2), M(x, y, z, ry));
    put(mat.deck, boxT(0.011, 0.0008, 0.008, 0.02), M(x, y + 0.0004, z, ry));
  }
  const ropeCoil = (x, y, z, r = 0.0032) => { for (let i = 0; i < 3; i++) put(mat.rope, new THREE.TorusGeometry(r - i * 0.0006, 0.0006, 5, 16).rotateX(Math.PI / 2), M(x, y + 0.0006 + i * 0.0011, z)); };
  const atTown = (u, v, y) => { const [x, z] = town(u, v); return [x, y, z]; };

  // quay: bollards, barrels, crates, pots, nets drying on a frame
  for (const u of [0.05, 0.11, 0.18, 0.24, 0.3, 0.355]) { const [x, y, z] = atTown(u, QUAY.v1 + 0.004, QUAY.y); put(mat.dark, cylT(0.0024, 0.0028, 0.006, 10, 0.02), M(x, y + 0.003, z)); put(mat.dark, cylT(0.0032, 0.0032, 0.0012, 10, 0.02), M(x, y + 0.0062, z)); }
  for (const [u, v, s, l] of [[0.215, 0.168, 1, 0], [0.228, 0.172, 1, 0], [0.221, 0.181, 1, 0], [0.24, 0.2, 1.05, 1], [0.355, 0.17, 1, 0], [0.362, 0.18, 0.95, 0], [0.09, 0.2, 1, 0], [-0.04, 0.168, 1, 0], [0.33, 0.215, 1, 1]]) barrel(...atTown(u, v, QUAY.y + 0.0015), s, l);
  for (const [u, v, s] of [[0.12, 0.17, 0.01], [0.128, 0.182, 0.009], [0.123, 0.175, 0.008], [0.29, 0.245, 0.011], [0.3, 0.232, 0.009]]) { const [x, y, z] = atTown(u, v, QUAY.y + 0.0015); crate(x, y, z, s); }
  { const [x, y, z] = atTown(0.123, 0.175, QUAY.y + 0.0095); crate(x, y, z, 0.008); }
  for (const [u, v] of [[0.06, 0.235], [0.066, 0.226], [0.054, 0.226]]) lobsterPot(...atTown(u, v, QUAY.y + 0.0055), TH);
  { const [x, y, z] = atTown(0.06, 0.231, QUAY.y + 0.0105); lobsterPot(x, y, z, TH); }
  ropeCoil(...atTown(0.2, 0.245, QUAY.y + 0.0015)); ropeCoil(...atTown(0.32, 0.25, QUAY.y + 0.0015), 0.0028);
  // net drying frame
  {
    const F = mul(M(...atTown(0.16, 0.215, QUAY.y), TH), M(0, 0, 0));
    for (const sx of [-0.025, 0.025]) put(mat.hull, cylT(0.0009, 0.0011, 0.03, 6, 0.02), mul(F, M(sx, 0.015, 0)));
    put(mat.hull, cylT(0.0008, 0.0008, 0.054, 6, 0.02), mul(F, M(0, 0.029, 0, 0, 0, Math.PI / 2)));
    const pg = new THREE.PlaneGeometry(0.05, 0.026, 12, 8), pp = pg.attributes.position, uv = pg.attributes.uv;
    for (let i = 0; i < pp.count; i++) { const x = pp.getX(i), y = pp.getY(i); pp.setZ(i, 0.0025 * Math.sin(x * 160) * (0.5 - y / 0.026) + 0.003 * (1 - (2 * x / 0.05) ** 2) * (0.5 - y / 0.026)); uv.setXY(i, uv.getX(i) * 2.4, uv.getY(i) * 1.25); }
    pg.computeVertexNormals();
    put(net, pg, mul(F, M(0, 0.016, 0)));
  }
  // a wooden quay crane with a crate on its hook
  {
    const F = M(...atTown(0.262, QUAY.v1 - 0.01, QUAY.y), TH + 0.5), C = (m) => mul(F, m);
    put(mat.wall, boxT(0.012, 0.004, 0.012, 0.025), C(M(0, 0.002, 0)));
    put(mat.hull, boxT(0.0042, 0.056, 0.0042, 0.02), C(M(0, 0.03, 0)));
    put(mat.hull, boxT(0.0032, 0.0032, 0.046, 0.02), C(M(0, 0.05, 0.014, 0, -0.35)));
    put(mat.hull, boxT(0.0026, 0.0026, 0.03, 0.02), C(M(0, 0.036, 0.009, 0, 0.75)));
    put(mat.hull, cylT(0.0035, 0.0035, 0.007, 10, 0.02), C(M(0, 0.016, -0.004, 0, 0, Math.PI / 2)));
    put(mat.rope, cylT(0.0003, 0.0003, 0.034, 3, 0.02), C(M(0, 0.042, 0.035)));
    put(mat.dark, new THREE.TorusGeometry(0.0012, 0.0003, 4, 8), C(M(0, 0.0245, 0.035)));
    crate(...V3(0, 0.017, 0.035).applyMatrix4(F).toArray(), 0.008, TH + 0.2);
    for (const sx of [-1, 1]) put(mat.rope, cylT(0.0002, 0.0002, 0.006, 3, 0.02), C(M(sx * 0.0018, 0.0255, 0.035, 0, 0, sx * 0.5)));
  }
  // fish baskets and more cargo along the quay
  for (const [u, v] of [[0.085, 0.24], [0.092, 0.247], [0.1, 0.238], [0.36, 0.235], [0.352, 0.243]]) {
    const [x, y, z] = atTown(u, v, QUAY.y + 0.0012);
    put(mat.crate, cylT(0.0042, 0.0034, 0.005, 10, 0.012, true), M(x, y + 0.0025, z));
    put(mat.paint, new THREE.CircleGeometry(0.0038, 10).rotateX(-Math.PI / 2), M(x, y + 0.0042, z));
  }
  for (const [u, v, s] of [[0.045, 0.2, 0.011], [0.053, 0.21, 0.009], [0.33, 0.245, 0.01]]) { const [x, y, z] = atTown(u, v, QUAY.y + 0.0015); crate(x, y, z, s); }
  // a net heaped over a row of barrels by the tavern
  {
    const pg = new THREE.PlaneGeometry(0.03, 0.022, 14, 10), pp = pg.attributes.position, uv = pg.attributes.uv;
    for (let i = 0; i < pp.count; i++) { const x = pp.getX(i), y = pp.getY(i), r = Math.hypot(x / 0.015, y / 0.011); pp.setZ(i, 0.007 * Math.max(0, 1 - r * r) + 0.0008 * Math.sin(x * 400 + y * 300)); uv.setXY(i, uv.getX(i) * 1.4, uv.getY(i)); }
    pg.rotateX(-Math.PI / 2); pg.computeVertexNormals();
    put(net, pg, M(...atTown(0.22, 0.2, QUAY.y + 0.001), TH));
  }

  // tavern: a hanging sign, benches and a table outside
  {
    const F = tavern.B, d = tavern.d;
    put(mat.dark, boxT(0.016, 0.0009, 0.0009, 0.02), mul(F, M(-0.044, 0.07, d / 2 + 0.008, Math.PI / 2)));
    put(mat.paint, boxT(0.013, 0.009, 0.0009, 0.015), mul(F, M(-0.044, 0.063, d / 2 + 0.012, Math.PI / 2)));
    for (const sx of [-0.03, 0.03]) {
      put(mat.deck, boxT(0.018, 0.0012, 0.004, 0.02), mul(F, M(sx, 0.006, d / 2 + 0.012)));
      for (const lx of [-0.007, 0.007]) put(mat.hull, boxT(0.001, 0.006, 0.0035, 0.02), mul(F, M(sx + lx, 0.003, d / 2 + 0.012)));
    }
    barrel(...new THREE.Vector3(0.0, 0, d / 2 + 0.022).applyMatrix4(F).toArray(), 1.1);
    put(mat.deck, cylT(0.007, 0.007, 0.0012, 12, 0.02), mul(F, M(0, 0.0126, d / 2 + 0.022)));
  }

  // the well in the little square on the middle row
  {
    const [x, y, z] = atTown(0.048, 0.03, ROWS[2].y);
    put(mat.wall, cylT(0.008, 0.0085, 0.008, 14, 0.025, true), M(x, y + 0.004, z));
    put(mat.cap, new THREE.TorusGeometry(0.0082, 0.0012, 6, 18).rotateX(Math.PI / 2), M(x, y + 0.0082, z));
    put(mat.dark, new THREE.CircleGeometry(0.0075, 14).rotateX(-Math.PI / 2), M(x, y + 0.004, z));
    for (const s of [-1, 1]) put(mat.hull, boxT(0.0012, 0.02, 0.0012, 0.02), M(x + s * 0.007 * CU, y + 0.01, z - s * 0.007 * SU, TH));
    put(mat.hull, cylT(0.0006, 0.0006, 0.016, 6, 0.02), mul(M(x, y + 0.017, z, TH), M(0, 0, 0, 0, 0, Math.PI / 2)));
    for (const s of [-1, 1]) put(mat.roofs[1], boxT(0.02, 0.0016, 0.011, 0.03), mul(M(x, y + 0.022, z, TH), M(0, 0, s * 0.004, 0, s * 0.55)));
    put(mat.hull, cylT(0.0016, 0.0013, 0.0025, 8, 0.02), M(x + 0.0005, y + 0.012, z));
  }
  // benches and flower pots along the lanes
  for (let r = 0; r < 3; r++) for (const p of parapetPosts.filter((pp) => pp.r === r)) {
    const B = mul(M(...atTown(p.u + 0.03, ROWS[r].v1 - 0.008, ROWS[r].y), TH), M());
    put(mat.deck, boxT(0.016, 0.0012, 0.0038, 0.02), mul(B, M(0, 0.006, 0)));
    for (const lx of [-0.006, 0.006]) put(mat.wall, boxT(0.0016, 0.0055, 0.0034, 0.02), mul(B, M(lx, 0.00275, 0)));
  }

  // ---------- harbour: jetty, breakwater, boats ----------
  const jettyTip = (() => {
    const [jx, jz] = town(0.2, QUAY.v1 + 0.012), JB = M(jx, 0, jz, TH), J = (m) => mul(JB, m), len = 0.17, dy = 0.022;
    // steps down from the quay
    const a = V3(0, 0, -0.012).applyMatrix4(JB), b = V3(0, 0, 0.012).applyMatrix4(JB);
    stairs(a.x, a.z, QUAY.y, b.x, b.z, dy + 0.001, 0.03, -0.02, false);
    put(mat.hull, boxT(0.0032, 0.004, len, 0.03), J(M(-0.012, dy - 0.003, len / 2 + 0.006)));
    put(mat.hull, boxT(0.0032, 0.004, len, 0.03), J(M(0.012, dy - 0.003, len / 2 + 0.006)));
    for (let z = 0.013; z < len + 0.004; z += 0.0055) put(mat.deck, boxT(0.034, 0.0018, 0.0048, 0.03), J(M((R() - 0.5) * 0.001, dy + (R() - 0.5) * 0.0004, z, (R() - 0.5) * 0.04)));
    for (let z = 0.02; z < len + 0.01; z += 0.028) for (const sx of [-1, 1]) {
      const tall = z > len - 0.03 || R() < 0.25, top = dy + (tall ? 0.016 : 0.004);
      put(mat.hull, cylT(0.0021, 0.0024, top + 0.12, 8, 0.02), J(M(sx * 0.0175, (top - 0.12) / 2, z)));
      if (z < len - 0.01) put(mat.hull, boxT(0.0016, 0.0016, 0.04, 0.02), J(M(sx * 0.0175, -0.016, z + 0.014, 0, sx * 0.0 + 0.62)));
    }
    for (let z = 0.02; z < len; z += 0.056) put(mat.hull, boxT(0.04, 0.0016, 0.0016, 0.02), J(M(0, -0.012, z, 0, 0, 0.45)));
    const lamp = lampPost(...V3(0.011, dy + 0.001, len - 0.003).applyMatrix4(JB).toArray(), 0.03);
    ropeCoil(...V3(-0.008, dy + 0.0009, len - 0.01).applyMatrix4(JB).toArray());
    return { JB, lamp, len, dy };
  })();
  // breakwater: a curving arm of boulders with a stone walk and a small beacon
  {
    const pts = [[0.372, 0.21], [0.4, 0.29], [0.425, 0.37], [0.43, 0.44]].map(([u, v]) => V3(...town(u, v), 0)).map((p) => V3(p.x, 0, p.y));
    const curve = new THREE.CatmullRomCurve3(pts);
    for (let i = 0; i < 9; i++) {
      const a = curve.getPoint(i / 9), b = curve.getPoint((i + 1) / 9);
      wallSeg(a.x, a.z, b.x, b.z, -0.12, 0.028, 0.022, mat.wall, mat.cap);
    }
    for (let i = 0; i <= 26; i++) {
      const p = curve.getPoint(i / 26), t = curve.getTangent(i / 26), n = V3(-t.z, 0, t.x);
      for (const s of [-1, 1]) { const r = rr(0.011, 0.019), o = 0.014 + r * 0.6; boulder(p.x + n.x * s * o, -0.004 - r * 0.3 + R() * 0.008, p.z + n.z * s * o, r, 0.75); }
    }
    const e = curve.getPoint(1);
    put(mat.wall, cylT(0.012, 0.014, 0.03, 14, 0.03), M(e.x, 0.043, e.z));
    put(mat.cap, cylT(0.0135, 0.0135, 0.003, 14, 0.03), M(e.x, 0.0585, e.z));
    quayLamps.push(lampPost(e.x, 0.06, e.z, 0.012));
  }

  // fishing boats
  const boats = [];
  function boatGeo(Lb, Bb, Db) {
    const ns = 22, na = 12, pos = [], uv = [], idx = [];
    for (let i = 0; i <= ns; i++) {
      const s = i / ns, e = Math.abs(2 * s - 1), half = (Bb / 2) * Math.max(1 - e ** 2.4, 0) ** 0.55, sheer = Db * 0.4 * e * e, depth = Db * (1 - 0.3 * e * e);
      for (let j = 0; j <= na; j++) { const a = (j / na) * Math.PI; pos.push((s - 0.5) * Lb, sheer - depth * Math.sin(a) ** 0.75, half * Math.cos(a)); uv.push((s * Lb) / 0.035, ((j / na) * (Bb + 2 * Db)) / 0.035); }
    }
    for (let i = 0; i < ns; i++) for (let j = 0; j < na; j++) { const a = i * (na + 1) + j, b = a + na + 1; idx.push(a, b, a + 1, a + 1, b, b + 1); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setIndex(idx); g.computeVertexNormals();
    const rim = (sgn) => { const p = []; for (let i = 0; i <= ns; i++) { const s = i / ns, e = Math.abs(2 * s - 1); p.push(V3((s - 0.5) * Lb, Db * 0.4 * e * e + 0.0004, sgn * (Bb / 2) * Math.max(1 - e ** 2.4, 0) ** 0.55)); } return new THREE.TubeGeometry(new THREE.CatmullRomCurve3(p), 30, 0.0008, 4); };
    return { g, rims: [rim(1), rim(-1)], half: (s) => (Bb / 2) * Math.max(1 - Math.abs(2 * s - 1) ** 2.4, 0) ** 0.55 };
  }
  const hullMats = [S('paintwood', { roughness: 0.75, side: THREE.DoubleSide }), S('paintwood', { color: 0xe8b0a0, roughness: 0.75, side: THREE.DoubleSide }), S('hullwood', { roughness: 0.7, side: THREE.DoubleSide })];
  function boat(x, z, ry, y, opts = {}) {
    const Lb = opts.L ?? 0.074, Bb = opts.B ?? 0.024, Db = 0.014, g = new THREE.Group(), bk = bucketer(), bg = boatGeo(Lb, Bb, Db);
    bk.put(opts.hm ?? pick(hullMats), bg.g);
    for (const r of bg.rims) bk.put(mat.hull, r);
    for (const s of [0.3, 0.55, 0.74]) bk.put(mat.deck, boxT(0.004, 0.0012, bg.half(s) * 2 - 0.001, 0.02), M((s - 0.5) * Lb, -0.0015, 0));
    bk.put(mat.deck, boxT(Lb * 0.6, 0.0008, Bb * 0.5, 0.025), M(0, -Db * 0.78, 0));
    if (opts.mast) {
      bk.put(mat.hull, cylT(0.0008, 0.0011, 0.06, 6, 0.02), M(Lb * 0.12, 0.026, 0));
      bk.put(mat.hull, cylT(0.0006, 0.0006, 0.04, 6, 0.02), mul(M(Lb * 0.12 - 0.02, 0.009, 0), M(0, 0, 0, 0, 0, Math.PI / 2 + 0.08)));
      bk.put(mat.sail, cylT(0.0022, 0.0018, 0.036, 8, 0.02), mul(M(Lb * 0.12 - 0.018, 0.0118, 0), M(0, 0, 0, 0, 0, Math.PI / 2 + 0.08)));
    }
    if (opts.cargo) { bk.put(mat.rope, new THREE.TorusGeometry(0.003, 0.0007, 5, 14).rotateX(Math.PI / 2), M(-Lb * 0.2, -0.006, 0.002)); bk.put(mat.deck, boxT(0.008, 0.006, 0.008, 0.02), M(Lb * 0.24, -0.006, -0.002, 0.3)); }
    bk.flush(g);
    g.position.set(x, y, z); g.rotation.set(opts.rx ?? 0, ry, opts.rz ?? 0, 'YXZ'); group.add(g);
    if (!opts.still) boats.push({ g, y, rx: opts.rx ?? 0, rz: opts.rz ?? 0, ph: R() * TAU, k: 2 + Math.floor(R() * 2) });
    return g;
  }
  {
    const JB = jettyTip.JB, P = (lx, lz) => V3(lx, 0, lz).applyMatrix4(JB);
    let p = P(-0.034, 0.09); boat(p.x, p.z, TH - Math.PI / 2 + 0.03, 0.004, { mast: true, hm: hullMats[0] });
    p = P(0.035, 0.12); boat(p.x, p.z, TH - Math.PI / 2 - 0.05, 0.004, { cargo: true, hm: hullMats[2] });
    p = P(0.036, 0.045); boat(p.x, p.z, TH - Math.PI / 2 + 0.02, 0.004, { L: 0.06, B: 0.021, hm: hullMats[1] });
    const [qx, qz] = town(0.31, QUAY.v1 + 0.032); boat(qx, qz, TH + 0.04, 0.004, { mast: true, cargo: true, hm: hullMats[0] });
    const [bx, bz] = town(0.06, 0.37); boat(bx, bz, TH + 0.9, 0.004, { L: 0.066, hm: hullMats[2] });
    // a boat hauled up on the shore west of the quay, lying on its side
    const [sx, sz] = town(-0.06, 0.25); boat(sx, sz, TH + 0.4, ground(sx, sz) + 0.008, { L: 0.06, B: 0.022, hm: hullMats[1], rx: 0.0, rz: 0.38, still: true });
    // mooring lines
    for (const [a, b] of [[P(-0.0175, 0.075), P(-0.03, 0.06)], [P(0.0175, 0.14), P(0.03, 0.15)], [P(0.0175, 0.03), P(0.032, 0.022)]]) {
      put(mat.rope, new THREE.TubeGeometry(new THREE.CatmullRomCurve3([V3(a.x, 0.03, a.z), V3((a.x + b.x) / 2, 0.012, (a.z + b.z) / 2), V3(b.x, 0.008, b.z)]), 8, 0.0004, 3));
    }
  }

  // ---------- lighthouse ----------
  const lampPos = (() => {
    const B = M(LH.x, LH.y, LH.z, 0.7), L = (m) => mul(B, m);
    put(mat.wall, cylT(0.066, 0.071, 0.03, 18, 0.03), L(M(0, 0.008, 0)));
    put(mat.cap, cylT(0.068, 0.068, 0.003, 18, 0.03), L(M(0, 0.0245, 0)));
    const y0 = 0.026, th = 0.421, Yt = y0 + th, rAt = (t) => 0.056 - 0.0185 * t ** 0.9;
    const pts = []; for (let i = 0; i <= 16; i++) { const t = i / 16; pts.push(V2(rAt(t), y0 + t * th)); }
    put(mat.tower, latheT(pts, 48, 14, th / 0.022), B);
    // two red bands
    for (const [t0, t1] of [[0.36, 0.46], [0.7, 0.8]]) { const bp = []; for (let i = 0; i <= 4; i++) { const t = lerp(t0, t1, i / 4); bp.push(V2(rAt(t) + 0.0004, y0 + t * th)); } put(mat.band, latheT(bp, 48, 14, ((t1 - t0) * th) / 0.022), B); }
    // door and windows facing the town
    put(mat.cap, boxT(0.022, 0.031, 0.006, 0.02), L(M(0, y0 + 0.0155, 0.053)));
    put(mat.paint, boxT(0.014, 0.024, 0.004, 0.02), L(M(0, y0 + 0.012, 0.0565)));
    put(mat.cap, boxT(0.026, 0.0028, 0.01, 0.02), L(M(0, y0 + 0.032, 0.054)));
    put(mat.cap, boxT(0.02, 0.003, 0.008, 0.02), L(M(0, y0 + 0.0015, 0.062)));
    for (const [t, ang] of [[0.25, 0.2], [0.52, -0.5], [0.62, 0.9], [0.88, 0.1]]) {
      const r = rAt(t), y = y0 + t * th, W = L(M(Math.sin(ang) * r, y, Math.cos(ang) * r, ang));
      put(mat.cap, boxT(0.011, 0.016, 0.005, 0.02), W);
      put(winGlow, boxT(0.0065, 0.011, 0.005, 0.02), mul(W, M(0, 0, 0.0008)));
      put(mat.dark, boxT(0.0009, 0.011, 0.0055, 0.02), mul(W, M(0, 0, 0.0008)));
    }
    // gallery on corbels, railing
    put(mat.tower, latheT([V2(rAt(1) - 0.001, Yt - 0.026), V2(rAt(1) + 0.004, Yt - 0.016), V2(0.052, Yt - 0.006), V2(0.059, Yt - 0.001), V2(0.059, Yt)], 48, 10, 1), B);
    put(mat.dark, cylT(0.0605, 0.0605, 0.005, 48, 0.03), L(M(0, Yt + 0.0025, 0)));
    for (let i = 0; i < 36; i++) { const a = (i / 36) * TAU; put(mat.dark, cylT(0.0006, 0.0006, 0.017, 4, 0.02), L(M(Math.sin(a) * 0.0585, Yt + 0.0135, Math.cos(a) * 0.0585))); }
    for (const yy of [Yt + 0.022, Yt + 0.0135]) put(mat.dark, new THREE.TorusGeometry(0.0585, 0.0008, 4, 72).rotateX(Math.PI / 2), L(M(0, yy, 0)));
    // lantern room
    const Yb = Yt + 0.023, Yg = Yb + 0.044;
    put(mat.dark, cylT(0.034, 0.034, Yb - Yt - 0.005, 16, 0.03), L(M(0, (Yb + Yt + 0.005) / 2, 0)));
    for (let i = 0; i < 12; i++) { const a = (i / 12) * TAU + Math.PI / 12; put(mat.dark, boxT(0.0016, 0.044, 0.0016, 0.02), L(M(Math.sin(a) * 0.0332, Yb + 0.022, Math.cos(a) * 0.0332, a))); }
    put(mat.dark, new THREE.TorusGeometry(0.0332, 0.0006, 4, 24).rotateX(Math.PI / 2), L(M(0, Yb + 0.022, 0)));
    const glass = new THREE.Mesh(new THREE.CylinderGeometry(0.0326, 0.0326, 0.044, 12, 1, true), new THREE.MeshStandardMaterial({ color: 0xfff0d8, transparent: true, opacity: 0.22, roughness: 0.05, emissive: 0xffb466, emissiveIntensity: 0.2, depthWrite: false }));
    glass.applyMatrix4(L(M(0, Yb + 0.022, 0))); glass.receiveShadow = true; glass.castShadow = false; glass.renderOrder = 2; group.add(glass);
    put(mat.dark, cylT(0.037, 0.035, 0.004, 24, 0.03), L(M(0, Yg + 0.002, 0)));
    put(mat.dome, new THREE.SphereGeometry(0.037, 28, 10, 0, TAU, 0, Math.PI / 2).scale(1, 0.72, 1), L(M(0, Yg + 0.004, 0)));
    put(mat.dark, new THREE.SphereGeometry(0.0055, 12, 8), L(M(0, Yg + 0.034, 0)));
    put(mat.dark, new THREE.ConeGeometry(0.0011, 0.022, 6), L(M(0, Yg + 0.05, 0)));
    // the lamp: a banded lens around a white hot core
    const lampY = Yb + 0.02;
    put(mat.dark, cylT(0.006, 0.009, 0.007, 12, 0.02), L(M(0, Yb + 0.0035, 0)));
    const lens = new THREE.Mesh(new THREE.CylinderGeometry(0.0125, 0.0125, 0.028, 24, 1), new THREE.MeshStandardMaterial({ color: 0x302010, emissive: 0xffc070, emissiveIntensity: 3.2, roughness: 0.2 }));
    lens.material.onBeforeCompile = (sh) => {
      sh.vertexShader = 'varying float vLy;\n' + sh.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\nvLy = position.y;');
      sh.fragmentShader = 'varying float vLy;\n' + sh.fragmentShader.replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\ntotalEmissiveRadiance *= 0.55 + 0.45 * pow(abs(sin(vLy * 560.0)), 0.6) + 1.2 * exp(-vLy * vLy * 30000.0);');
    };
    lens.applyMatrix4(L(M(0, lampY, 0))); lens.castShadow = false; lens.receiveShadow = false; group.add(lens);
    for (const yy of [lampY - 0.0145, lampY + 0.0145]) put(mat.iron, cylT(0.0135, 0.0135, 0.0015, 24, 0.02), L(M(0, yy, 0)));
    return V3(0, lampY, 0).applyMatrix4(B);
  })();
  // low stone walls round the lighthouse yard and the churchyard, open toward the town
  function yardWall(pad, y, open) {
    const ptsW = [];
    for (let i = 0; i < 40; i++) {
      const a = (i / 40) * TAU, dx = Math.cos(a), dz = Math.sin(a); let lo = 0, hi = 0.3;
      for (let k = 0; k < 24; k++) { const m = (lo + hi) / 2; if (sdPad(pad, pad.cx + dx * m, pad.cz + dz * m) < -0.005) lo = m; else hi = m; }
      ptsW.push([pad.cx + dx * lo, pad.cz + dz * lo, a]);
    }
    for (let i = 0; i < 40; i++) {
      const [x0, z0, a] = ptsW[i], [x1, z1] = ptsW[(i + 1) % 40], deg = ((a * 180) / Math.PI + 360) % 360;
      if (open(deg)) continue;
      wallSeg(x0, z0, x1, z1, y - 0.01, y + 0.008, 0.005, mat.wall, mat.cap);
    }
  }
  yardWall(LHP, LH.y, (deg) => deg > 340 || deg < 25);
  yardWall(CHP, CHP.y, (deg) => deg > 150 && deg < 200);
  yardWall(WP, WP.y, (deg) => deg > 300 || deg < 20 || (deg > 60 && deg < 85));
  climb(...town(ROWS[2].u0 + 0.014, 0.045), ROWS[2].y, WP, WP.y, 0.07);

  // ---------- rocks on the coast and the cliffs ----------
  for (let n = 0, tries = 0; n < 60 && tries < 6000; tries++) {
    const x = rr(-0.7, 0.66), z = rr(-0.48, 0.52), { h, pad } = height(x, z);
    if (pad < 0.03 || h < -0.05 || h > 0.035) continue;
    const r = rr(0.012, 0.03); boulder(x, h - r * 0.25, z, r, rr(0.6, 0.95)); n++;
  }
  // sea stacks off the west cliff and the back
  for (const [x, z, r, sy] of [[-0.66, 0.02, 0.04, 2.2], [-0.62, -0.1, 0.03, 1.6], [-0.7, 0.12, 0.022, 1.2], [0.06, -0.47, 0.028, 1.3], [0.6, 0.16, 0.022, 1.1]]) boulder(x, -0.02, z, r, sy);
  {
    const g = mergeGeometries(rocks), m = new THREE.Mesh(g, terrainMat); m.castShadow = m.receiveShadow = true; m.name = 'rocks'; group.add(m);
  }

  // ---------- plants ----------
  const plantMat = new THREE.MeshStandardMaterial({ map: T.plants, alphaTest: 0.45, roughness: 0.95, color: 0xb8c2b0 });
  const plantT = { value: 0 };
  plantMat.onBeforeCompile = (sh) => {
    sh.uniforms.uT = plantT;
    sh.vertexShader = 'uniform float uT;\n' + sh.vertexShader.replace('#include <begin_vertex>', /* glsl */ `#include <begin_vertex>
      float sw = fract(uv.y * 2.0); sw *= sw;
      float ph = position.x * 60.0 + position.z * 45.0;
      transformed.x += sw * 0.0022 * (sin(uT * ${((TAU * 3) / LOOP).toFixed(6)} + ph) + 0.5 * sin(uT * ${((TAU * 7) / LOOP).toFixed(6)} + ph * 1.7));
      transformed.z += sw * 0.0012 * sin(uT * ${((TAU * 5) / LOOP).toFixed(6)} + ph * 0.7);`);
  };
  const PQ = { pine: [0, 0.5, 0.1], gorse: [0.5, 0.5, 0.12], grass: [0, 0, 0.105], dead: [0.5, 0, 0.125] };
  function plant(type, x, y, z, size, ry = R() * TAU) {
    const [u0, v0, base] = PQ[type];
    for (let k = 0; k < 2; k++) for (const side of [0, Math.PI]) {
      const g = new THREE.PlaneGeometry(size, size), uv = g.attributes.uv, nr = g.attributes.normal;
      for (let i = 0; i < uv.count; i++) { uv.setXY(i, u0 + 0.003 + uv.getX(i) * 0.494, v0 + 0.003 + uv.getY(i) * 0.494); nr.setXYZ(i, 0, 0.94, 0.34); }
      put(plantMat, g, mul(M(x, y + size / 2 - base * size, z, ry + k * Math.PI / 2 + side), M()));
    }
  }
  for (let n = 0, tries = 0; n < 120 && tries < 8000; tries++) {
    const x = rr(-0.64, 0.56), z = rr(-0.44, 0.44), { h, pad } = height(x, z);
    if (pad < 0.014 || h < 0.012) continue;
    const s = Math.hypot(height(x + 0.004, z).h - height(x - 0.004, z).h, height(x, z + 0.004).h - height(x, z - 0.004).h) / 0.008;
    if (s > 0.9) continue;
    const t = h < 0.07 ? pick(['grass', 'grass', 'gorse']) : h > 0.2 && R() < 0.35 ? 'pine' : pick(['gorse', 'grass', 'gorse', 'pine']);
    const size = { pine: rr(0.04, 0.065), gorse: rr(0.016, 0.026), grass: rr(0.014, 0.022), dead: 0.05 }[t];
    plant(t, x, h - 0.001, z, size, rr(-0.3, 0.3)); n++;
  }
  // a dead tree on the cliff edge by the lighthouse, gorse in the yard, tufts against the terrace walls
  plant('dead', ...(() => { const [x, z] = padXZ(LHP, -0.085, 0.04); return [x, ground(x, z) - 0.002, z]; })(), 0.05, 0.2);
  for (const [pu, pv] of [[0.06, -0.04], [-0.075, 0.05], [0.07, 0.085]]) { const [x, z] = padXZ(LHP, pu, pv); plant('gorse', x, LH.y, z, rr(0.016, 0.022)); }
  for (let r = 0; r < 4; r++) for (let i = 0; i < 6; i++) { const u = rr(ROWS[r].u0 + 0.02, ROWS[r].u1 - 0.02), [x, z] = town(u, ROWS[r].v1 - 0.004); if (r < 3) plant('grass', x, ROWS[r].y, z, rr(0.01, 0.014)); }

  main.flush(group);

  // ---------- warm point lights (no shadows) ----------
  const pl = (p, i, dist = 0.3) => { const l = new THREE.PointLight(0xffa955, i, dist, 2); l.position.copy(p); l.castShadow = false; group.add(l); return l; };
  const lights = [
    pl(tavern.front(0.0405, 0.031), 0.006),
    pl(jettyTip.lamp.clone().add(V3(0, -0.004, 0)), 0.005),
    pl(quayLamps[1].clone().add(V3(0, -0.004, 0)), 0.005),
  ];
  for (let r = 0; r < 3; r++) { const ls = lamps.filter((l) => l.r === r); if (ls.length) lights.push(pl(ls[Math.floor(ls.length / 2)].pos.clone().add(V3(0, -0.004, 0.004)), 0.004)); }

  // ---------- chimney smoke ----------
  const puffTex = [0, 1, 2, 3].map((i) => { const t = T.puffs.clone(); t.repeat.set(0.5, 0.5); t.offset.set((i % 2) * 0.5, i < 2 ? 0.5 : 0); t.needsUpdate = true; return t; });
  const smoke = [];
  for (const c of chimneys) for (let k = 0; k < 4; k++) {
    const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: puffTex[(k + smoke.length) % 4], color: 0x7c848e, transparent: true, opacity: 0, depthWrite: false }));
    s.position.copy(c); group.add(s); smoke.push({ s, c, k, off: R(), rot: R() * TAU });
  }

  const shore = [...COAST.map(([x, z, r]) => [x, z, r]), [...town(0.2, 0.2), 0.08]];
  const ph = (t, k) => (TAU * k * t) / LOOP;
  function update(t) {
    for (const f of FLICKER) f.m.emissiveIntensity = f.base * (1 + 0.07 * Math.sin(ph(t, 5 + f.i) + f.i * 1.3) + 0.04 * Math.sin(ph(t, 17 + 2 * f.i) + f.i));
    for (const b of boats) { b.g.position.y = b.y + 0.0011 * Math.sin(ph(t, b.k) + b.ph); b.g.rotation.x = b.rx + 0.045 * Math.sin(ph(t, b.k + 1) + b.ph * 2); b.g.rotation.z = b.rz + 0.02 * Math.sin(ph(t, b.k) + b.ph + 1); }
    for (const s of strings) s.g.quaternion.copy(s.q).multiply(_q.setFromAxisAngle(V3(1, 0, 0), s.amp * Math.sin(ph(t, s.k) + s.ph)));
    for (const p of smoke) {
      const f = (t / 4 + p.k / 4 + p.off) % 1;
      p.s.position.set(p.c.x + f * 0.03 + f * f * 0.02, p.c.y + f * 0.03, p.c.z + f * 0.006);
      p.s.scale.setScalar(0.008 + f * 0.022);
      p.s.material.opacity = 0.55 * Math.sin(Math.PI * f) ** 1.5;
      p.s.material.rotation = p.rot + f * 0.6;
    }
    plantT.value = t;
  }
  update(0);
  return { group, update, lampPos, shore };
}
