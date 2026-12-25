// The sailing ship: a lofted three-master with planked decks, gun ports, rigging and moving cloth.
// Local frame: bow toward +x, y up, origin at the waterline amidships. Scene units (the bottle's inner radius is 1).
// Every texture is a Nano Banana 3 tile from assets/tex. Shapes, motion and light are code.
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { std, LOOP, TAU, clamp, smooth } from './world.js';

const V3 = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
const lerp = (a, b, t) => a + (b - a) * t;
const Y = V3(0, 1, 0);

// ---------------------------------------------------------------- hull lines
const BOT = -0.046, BM = 0.087, YM = 0.018;
// the stern line: sternpost below the water, a raked transom above it
const XS = (y) => -0.338 - 0.038 * smooth(-0.04, 0.16, y);
// the stem: a quarter curve that sweeps forward as it rises
const XB = (y) => { const q = clamp((0.115 - y) / 0.165, 0, 1); return 0.29 + 0.08 * Math.sqrt(1 - q * q); };
const X = (s, y) => lerp(XS(y), XB(y), s);
const sOf = (x, y) => (x - XS(y)) / (XB(y) - XS(y));
// rail height: a low waist, a forecastle, then quarterdeck and poop stepping up toward the stern
const TOP = (s) => 0.074 + 0.026 * smooth(0.79, 0.82, s) + 0.036 * smooth(0.31, 0.28, s) + 0.03 * smooth(0.135, 0.11, s) + 0.014 * smooth(0.04, 0, s);
// the smooth sheer that the wales follow
const WS = (s) => 0.047 + 0.05 * (1 - s) ** 4 + 0.03 * s ** 4;
// deck heights and where each deck ends
const DM = 0.05, DQ = 0.088, DP = 0.118, DF = 0.078, SQ = 0.27, SP = 0.1, SF = 0.83;
const deckAt = (s) => (s < SP ? DP : s < SQ ? DQ : s > SF ? DF : DM);

// half breadth at station s (0 stern, 1 stem) and height y
function W(s, y) {
  const hn = clamp((y - BOT) / (0.16 - BOT), 0, 1);
  let p;
  if (s > 0.55) { const q = Math.min(1, (s - 0.55) / 0.45); p = Math.pow(Math.max(0, 1 - q * q), 0.5 + 0.35 * (1 - hn)); }
  else { const q = (0.55 - s) / 0.55; p = 1 - 0.15 * q * q; }
  const pS = s > 0.55 ? 2.0 : 1.45 + 0.85 * smooth(0.0, 0.42, s);
  let w;
  if (y <= YM) { const q = clamp((YM - y) / (YM - BOT), 0, 1); w = Math.pow(Math.max(0, 1 - Math.pow(q, pS)), 1 / pS); }
  else { const q = (y - YM) / 0.14; w = 1 - 0.17 * Math.pow(q, 1.6); }
  // below the transom the run closes onto the sternpost
  const close = 1 - (1 - smooth(0.0, 0.32, s)) * smooth(0.012, BOT, y);
  return BM * p * w * close;
}
const HP = (s, y, side = 1) => V3(X(s, y), y, side * W(s, y));
// outward hull normal
function HN(s, y, side = 1) {
  const e = 1e-3;
  const xs = (X(s + e, y) - X(s - e, y)) / (2 * e), ws = (W(s + e, y) - W(s - e, y)) / (2 * e);
  const xy = (X(s, y + e) - X(s, y - e)) / (2 * e), wy = (W(s, y + e) - W(s, y - e)) / (2 * e);
  const n = V3(-ws, ws * xy - xs * wy, xs).normalize(); n.z *= side; return n;
}
// a matrix whose x runs along the hull (aft on the port side), y up the side and z out of it
function hullFrame(s, y, side, off = 0) {
  const e = 1e-3, N = HN(s, y, side), P = HP(s, y, side).addScaledVector(N, off);
  const T = V3(X(s + e, y) - X(s - e, y), 0, side * (W(s + e, y) - W(s - e, y))).normalize();
  if (side < 0) T.negate();
  T.addScaledVector(N, -T.dot(N)).normalize();
  const U = V3().crossVectors(N, T);
  return new THREE.Matrix4().makeBasis(T, U, N).setPosition(P);
}

// ---------------------------------------------------------------- geometry helpers
// a grid surface. f(u, v) returns [x, y, z, U, V]. The front face points along dP/du x dP/dv unless flip is set.
function grid(nu, nv, f, flip = false, groupOf = null) {
  const pos = [], uv = [], idx = [[], []];
  for (let j = 0; j <= nv; j++) for (let i = 0; i <= nu; i++) { const r = f(i / nu, j / nv, i, j); pos.push(r[0], r[1], r[2]); uv.push(r[3], r[4]); }
  for (let j = 0; j < nv; j++) for (let i = 0; i < nu; i++) {
    const a = j * (nu + 1) + i, b = a + 1, d = a + nu + 1, c = d + 1, L = idx[groupOf ? groupOf(i, j) : 0];
    if (flip) L.push(a, d, b, b, d, c); else L.push(a, b, d, b, c, d);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.setIndex([...idx[0], ...idx[1]]);
  if (groupOf) { g.addGroup(0, idx[0].length, 0); g.addGroup(idx[0].length, idx[1].length, 1); }
  g.computeVertexNormals();
  return g;
}
// mirror a starboard piece to port
function mirrorZ(g) {
  const m = g.clone(); m.scale(1, 1, -1);
  const ix = m.index.array; for (let i = 0; i < ix.length; i += 3) { const t = ix[i + 1]; ix[i + 1] = ix[i + 2]; ix[i + 2] = t; }
  return m;
}
// sweep a closed profile [[out, up], ...] along a path with sharp edges. outs and ups give the frame at each point.
function sweep(pts, outs, ups, prof, tile = 0.05) {
  const pos = [], nor = [], uv = [], idx = [], n = pts.length, m = prof.length, acc = [0];
  for (let i = 1; i < n; i++) acc.push(acc[i - 1] + pts[i].distanceTo(pts[i - 1]));
  const T0 = V3().subVectors(pts[1], pts[0]), hand = V3().crossVectors(outs[0], ups[0]).dot(T0) > 0;
  let ccw = 0; for (let k = 0; k < m; k++) { const a = prof[k], b = prof[(k + 1) % m]; ccw += a[0] * b[1] - b[0] * a[1]; }
  const flip = hand !== ccw > 0;
  let per = 0;
  for (let k = 0; k < m; k++) {
    const p0 = prof[k], p1 = prof[(k + 1) % m], ex = p1[0] - p0[0], ey = p1[1] - p0[1], el = Math.hypot(ex, ey);
    const sg = ccw > 0 ? 1 : -1, nx = (sg * ey) / el, ny = (-sg * ex) / el, base = pos.length / 3;
    for (let i = 0; i < n; i++) {
      const P = pts[i], O = outs[i], U = ups[i];
      for (const [q, pv] of [[p0, per], [p1, per + el]]) {
        pos.push(P.x + O.x * q[0] + U.x * q[1], P.y + O.y * q[0] + U.y * q[1], P.z + O.z * q[0] + U.z * q[1]);
        const nn = V3(O.x * nx + U.x * ny, O.y * nx + U.y * ny, O.z * nx + U.z * ny).normalize(); nor.push(nn.x, nn.y, nn.z);
        uv.push(acc[i] / tile, pv / tile);
      }
    }
    for (let i = 0; i < n - 1; i++) { const a = base + i * 2, b = a + 1, c = a + 2, d = a + 3; if (flip) idx.push(a, c, b, b, c, d); else idx.push(a, b, c, b, d, c); }
    per += el;
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.setIndex(idx); return g;
}
// frames along a path: out is perpendicular to the path and to the hint, up completes the frame
function framesAlong(pts, hint) {
  const outs = [], ups = [];
  for (let i = 0; i < pts.length; i++) {
    const T = V3().subVectors(pts[Math.min(i + 1, pts.length - 1)], pts[Math.max(i - 1, 0)]).normalize();
    const H = typeof hint === 'function' ? hint(i) : hint;
    const O = V3().crossVectors(T, H).normalize(); outs.push(O); ups.push(V3().crossVectors(O, T).normalize());
  }
  return { outs, ups };
}
function uvs(g, su, sv, swap = false) { const a = g.attributes.uv; for (let i = 0; i < a.count; i++) { const u = a.getX(i), v = a.getY(i); if (swap) a.setXY(i, v * su, u * sv); else a.setXY(i, u * su, v * sv); } return g; }
// UVs from local positions, picked by the dominant normal axis, so boxes tile in real distances (planks along x)
function planar(g, tile) {
  const p = g.attributes.position, n = g.attributes.normal, a = g.attributes.uv;
  for (let i = 0; i < p.count; i++) {
    const ax = Math.abs(n.getX(i)), ay = Math.abs(n.getY(i)), az = Math.abs(n.getZ(i)), x = p.getX(i), y = p.getY(i), z = p.getZ(i);
    if (ax >= ay && ax >= az) a.setXY(i, z / tile, y / tile); else if (ay >= az) a.setXY(i, x / tile, z / tile); else a.setXY(i, x / tile, y / tile);
  }
  return g;
}
const box = (w, h, d, tile = 0.05) => planar(new THREE.BoxGeometry(w, h, d), tile);
const _q = new THREE.Quaternion(), _e = new THREE.Euler(), _m = new THREE.Matrix4(), ONE = V3(1, 1, 1);
function place(g, x, y, z, rx = 0, ry = 0, rz = 0) { _e.set(rx, ry, rz, 'YXZ'); _q.setFromEuler(_e); return g.applyMatrix4(_m.compose(V3(x, y, z), _q, ONE)); }
// move a piece built along +y (centred on the origin) so that it runs from a to b
function span(g, a, b) { const d = V3().subVectors(b, a); _q.setFromUnitVectors(Y, d.clone().normalize()); return g.applyMatrix4(_m.compose(V3().addVectors(a, b).multiplyScalar(0.5), _q, ONE)); }

export function build(T) {
  const group = new THREE.Group();
  const lift = (r, g, b) => new THREE.Color(r, g, b);
  const M = {
    hull: std(T, 'hullwood', { color: lift(1.75, 1.45, 1.2), roughness: 0.72 }),
    band: std(T, 'paintwood', { color: lift(0.95, 1.0, 1.0), roughness: 0.8, bump: 0.6 }),
    wale: std(T, 'hullwood', { color: lift(0.62, 0.52, 0.46), roughness: 0.55 }),
    wood: std(T, 'hullwood', { color: lift(2.3, 1.85, 1.4), roughness: 0.7 }),
    spar: std(T, 'hullwood', { color: lift(2.6, 2.0, 1.45), roughness: 0.65 }),
    deck: std(T, 'deckwood', { color: lift(0.95, 0.9, 0.82), roughness: 0.85 }),
    paint: std(T, 'paintwood', { roughness: 0.8, side: THREE.DoubleSide }),
    iron: std(T, 'iron', { color: lift(1.1, 1.1, 1.1), roughness: 0.45, metalness: 0.55 }),
    stern: std(T, 'stern', { glow: 2.6, roughness: 0.65 }),
    grate: std(T, 'rope', { roughness: 0.9 }),
    net: std(T, 'rope', { roughness: 0.9, side: THREE.DoubleSide }),
    sail: std(T, 'sail', { color: lift(1.08, 0.84, 0.6), roughness: 0.9, side: THREE.DoubleSide }),
    flag: std(T, 'sail', { color: 0x8c1712, roughness: 0.85, side: THREE.DoubleSide }),
    rope: new THREE.MeshStandardMaterial({ color: 0x23180f, roughness: 0.9 }),
    dark: new THREE.MeshStandardMaterial({ color: 0x0a0705, roughness: 1 }),
    glass: new THREE.MeshStandardMaterial({ color: 0x5a3a1c, emissive: 0xffa850, emissiveIntensity: 3.4, roughness: 0.35 }),
    glow: new THREE.MeshStandardMaterial({ color: 0x2a1608, emissive: 0xff9a40, emissiveIntensity: 1.6, roughness: 1 }),
  };
  M.hull.vertexColors = true;
  // the band's boards run along the hull: turn the paintwood tile a quarter turn
  for (const k of ['map', 'normalMap']) { const t = M.band[k].clone(); t.center.set(0.5, 0.5); t.rotation = Math.PI / 2; t.needsUpdate = true; M.band[k] = t; }
  // the net lets light through between its knots
  M.net.alphaMap = T.rope.map; M.net.alphaTest = 0.42;

  const parts = {};
  const put = (k, g) => { (parts[k] ||= []).push(g); return g; };
  const both = (k, g) => { put(k, g); put(k, mirrorZ(g)); return g; };
  const addMesh = (g, m) => { const o = new THREE.Mesh(g, m); o.castShadow = o.receiveShadow = true; group.add(o); return o; };
  const putAt = (k, g, F) => put(k, g.applyMatrix4(F));

  // ---------------------------------------------------------------- hull planking
  // rows: keel to waterline, waterline to the lower wale, the painted band between the wales, then up to the rail
  const NS = 150, NR = 30, TH = 0.055;
  const rowsAt = (s) => {
    const ys = [], w1 = WS(s) - 0.026, w2 = WS(s), top = TOP(s);
    for (let i = 0; i <= 14; i++) ys.push(lerp(BOT, 0, i / 14));
    for (let i = 1; i <= 4; i++) ys.push(lerp(0, w1, i / 4));
    for (let i = 1; i <= 4; i++) ys.push(lerp(w1, w2, i / 4));
    for (let i = 1; i <= 8; i++) ys.push(lerp(w2, top, i / 8));
    return ys;
  };
  const rows = []; for (let i = 0; i <= NS; i++) rows.push(rowsAt(i / NS));
  const P = (i, j) => HP(i / NS, rows[i][j]);
  const uArc = [], vArc = [];
  for (let j = 0; j <= NR; j++) { let a = 0; const r = [0]; for (let i = 1; i <= NS; i++) r.push((a += P(i, j).distanceTo(P(i - 1, j)))); const c = r[NS / 2]; uArc.push(r.map((x) => (x - c) / TH)); }
  for (let i = 0; i <= NS; i++) { let a = 0; const r = [0]; for (let j = 1; j <= NR; j++) r.push((a += P(i, j).distanceTo(P(i, j - 1)))); vArc.push(r.map((x) => x / TH)); }
  const hullG = grid(NS, NR, (u, v, i, j) => { const p = P(i, j); return [p.x, p.y, p.z, uArc[j][i], vArc[i][j]]; }, false, (i, j) => (j >= 18 && j < 22 ? 1 : 0));
  { const pa = hullG.attributes.position, col = [];
    for (let k = 0; k < pa.count; k++) { const w = smooth(-0.03, 0.004, pa.getY(k)); col.push(lerp(0.3, 1, w), lerp(0.36, 1, w), lerp(0.33, 1, w)); }
    hullG.setAttribute('color', new THREE.Float32BufferAttribute(col, 3)); }
  addMesh(hullG, [M.hull, M.band]); addMesh(mirrorZ(hullG), [M.hull, M.band]);

  // the transom: one painted stern gallery with glowing windows, bulging slightly aft
  const T0 = TOP(0), WT = W(0, YM), bulge = (y) => 0.012 * smooth(BOT, 0.03, y);
  put('stern', grid(24, 30, (u, v) => { const y = lerp(BOT, T0, v), t = u * 2 - 1, w = W(0, y); return [XS(y) - bulge(y) * (1 - t * t), y, t * w, 0.5 + (0.47 * t * w) / WT, lerp(0.02, 0.985, v)]; }));
  put('paint', grid(12, 4, (u, v) => { const y = lerp(DP, T0, v), t = u * 2 - 1, w = W(0, y) - 0.002; return [XS(y) + 0.003, y, t * w, (t * w) / 0.05, y / 0.05]; }, true));

  // bulwark linings, decks and the bulkheads at each deck break
  const lining = (s0, s1, yd, n) => both('paint', grid(n, 3, (u, v) => { const s = lerp(s0, s1, u), y = lerp(yd, TOP(s), v), x = X(s, y); return [x, y, Math.max(0, W(s, y) - 0.0025), x / 0.05, y / 0.05]; }, true));
  lining(0, SP, DP, 10); lining(SP, SQ, DQ, 18); lining(SQ, SF, DM, 56); lining(SF, 0.997, DF, 22);
  const deck = (s0, s1, y, ns) => put('deck', grid(ns, 12, (u, v) => { const s = lerp(s0, s1, u), t = v * 2 - 1, x = X(s, y), w = Math.max(0, W(s, y) - 0.0015); return [x, y + 0.003 * (1 - t * t), t * w, x / 0.07, (t * w) / 0.07]; }, true));
  deck(0, SP + 0.004, DP, 10); deck(0, SQ + 0.004, DQ, 24); deck(SQ - 0.01, 0.995, DM, 70); deck(SF - 0.004, 0.995, DF, 18);
  const bulk = (s, y0, y1, fwd) => put('paint', grid(16, 4, (u, v) => { const t = u * 2 - 1, y = lerp(y0, y1, v), w = W(s, y) - 0.002; return [X(s, y), y, t * w, (t * w) / 0.05, y / 0.05]; }, fwd));
  bulk(SQ, DM, DQ + 0.003, true); bulk(SP, DQ, DP + 0.003, true); bulk(SF, DM, DF + 0.003, false);
  // balustrades along the deck breaks
  const breakRail = (s, y, dir) => {
    const h = 0.021, w = W(s, y + h) - 0.004, x = X(s, y + h) + dir * 0.002;
    put('wood', place(box(0.0045, 0.003, 2 * w), x, y + h, 0));
    put('wood', place(box(0.006, 0.004, 2 * w), x - dir * 0.001, y + 0.003, 0));
    for (let z = -w + 0.004; z <= w - 0.003; z += 0.0068) put('wood', place(uvs(new THREE.CylinderGeometry(0.001, 0.0013, h, 6), 0.1, 0.4), x, y + h / 2, z));
  };
  breakRail(SQ, DQ, 1); breakRail(SP, DP, 1); breakRail(SF, DF, -1);

  // cap rails along the bulwarks and the taffrail across the stern
  for (const side of [1, -1]) {
    const pts = [], outs = [], ups = [];
    for (let i = 0; i <= 170; i++) { const s = Math.min(i / 170, 0.994), y = TOP(s); pts.push(HP(s, y, side)); const n = HN(s, y, side); n.y = 0; outs.push(n.normalize()); ups.push(Y.clone()); }
    put('wood', sweep(pts, outs, ups, [[-0.0045, -0.002], [0.0017, -0.002], [0.0017, 0.0025], [-0.0045, 0.0025]]));
  }
  { const pts = [], outs = [], ups = [];
    for (let i = 0; i <= 20; i++) { const t = i / 10 - 1; pts.push(V3(XS(T0) - bulge(T0) * (1 - t * t) + 0.001, T0, t * W(0, T0))); outs.push(V3(-1, 0, 0)); ups.push(Y.clone()); }
    put('wood', sweep(pts, outs, ups, [[-0.004, -0.002], [0.003, -0.002], [0.003, 0.005], [-0.004, 0.005]])); }

  // wales and mouldings along the smooth sheer
  const strake = (dy, side, th, h, key, s1 = 0.993) => {
    const pts = [], outs = [], ups = [];
    for (let i = 0; i <= 150; i++) { const s = lerp(0.0, s1, i / 150), y = WS(s) + dy; pts.push(HP(s, y, side)); const n = HN(s, y, side); outs.push(n); ups.push(Y.clone().addScaledVector(n, -n.y).normalize()); }
    put(key, sweep(pts, outs, ups, [[-0.001, -h], [th, -h], [th, h], [-0.001, h]]));
  };
  for (const side of [1, -1]) { strake(0, side, 0.003, 0.0034, 'wale'); strake(-0.026, side, 0.003, 0.0034, 'wale'); strake(0.015, side, 0.0016, 0.0016, 'wood', 0.985); strake(-0.033, side, 0.0012, 0.0012, 'wale'); }

  // the knee of the head: a curved plate forward of the stem, with head rails and a gilded figurehead
  { const ky = (t) => lerp(-0.004, 0.09, t), kx = (t) => XB(ky(t)) + 0.004 + 0.05 * Math.sin((Math.PI / 2) * t) ** 2;
    both('wood', grid(4, 20, (u, v) => { const y = ky(v), x = lerp(XB(y) - 0.004, kx(v), u); return [x, y, 0.0032, x / 0.05, y / 0.05]; }));
    const pts = []; for (let i = 0; i <= 20; i++) pts.push(V3(kx(i / 20), ky(i / 20), 0));
    const f = framesAlong(pts, V3(0, 0, 1)); put('wale', sweep(pts, f.outs, f.ups, [[-0.001, -0.0042], [0.003, -0.0042], [0.003, 0.0042], [-0.001, 0.0042]]));
    const top = V3(kx(1), ky(1), 0);
    for (const side of [1, -1]) for (const [dy, sx] of [[0, 0.3], [-0.016, 0.305]]) {
      const ss = sOf(sx, 0.08), y0 = TOP(ss) - 0.014 + dy, a = HP(sOf(sx, y0), y0, side).add(V3(0, 0, side * 0.002)), b = top.clone().add(V3(-0.006, dy * 0.5 - 0.002, side * 0.0045));
      const c = V3((a.x + b.x) / 2 + 0.01, (a.y + b.y) / 2 - 0.012, side * W(sOf((a.x + b.x) / 2, y0), y0) * 0.6), rp2 = [];
      for (let i = 0; i <= 16; i++) { const t = i / 16; rp2.push(V3().addScaledVector(a, (1 - t) ** 2).addScaledVector(c, 2 * t * (1 - t)).addScaledVector(b, t * t)); }
      const g2 = framesAlong(rp2, Y); put('wood', sweep(rp2, g2.outs, g2.ups, [[-0.0014, -0.0016], [0.0014, -0.0016], [0.0014, 0.0016], [-0.0014, 0.0016]]));
    }
    const fig = new THREE.LatheGeometry([[0.0001, 0], [0.0042, 0.002], [0.0052, 0.012], [0.0036, 0.022], [0.0022, 0.025], [0.0034, 0.029], [0.0032, 0.034], [0.0001, 0.036]].map(([r, h]) => new THREE.Vector2(r, h)), 10);
    const ua = fig.attributes.uv; for (let i = 0; i < ua.count; i++) ua.setXY(i, lerp(0.42, 0.58, ua.getX(i)), lerp(0.9, 0.98, ua.getY(i)));
    put('stern', fig.applyMatrix4(_m.compose(top.clone().add(V3(-0.004, -0.006, 0)), _q.setFromEuler(_e.set(0, 0, -0.75)), ONE))); }

  // keel, stem and sternpost
  { const pts = [];
    for (let i = 0; i <= 40; i++) { const s = lerp(0.02, 0.93, i / 40); pts.push(V3(X(s, BOT), BOT, 0)); }
    for (let i = 1; i <= 34; i++) { const y = lerp(BOT, 0.128, i / 34); pts.push(V3(XB(y), y, 0)); }
    const f = framesAlong(pts, V3(0, 0, 1));
    put('wale', sweep(pts, f.outs, f.ups, [[-0.003, -0.0035], [0.008, -0.0035], [0.008, 0.0035], [-0.003, 0.0035]])); }
  // rudder hung on the sternpost, with iron pintles
  { const a = V3(XS(BOT) - 0.002, BOT - 0.004, 0), b = V3(XS(0.035) - 0.002, 0.035, 0), rake = Math.atan2(b.x - a.x, b.y - a.y);
    const g = new THREE.BoxGeometry(0.02, 0.085, 0.0055); g.translate(-0.01, 0, 0); planar(g, 0.05);
    put('wood', g.applyMatrix4(_m.compose(V3().addVectors(a, b).multiplyScalar(0.5), _q.setFromEuler(_e.set(0, 0, -rake)), ONE)));
    for (let k = 0; k < 4; k++) { const p = a.clone().lerp(b, 0.15 + k * 0.22); put('iron', place(box(0.012, 0.0022, 0.0068), p.x - 0.004, p.y, 0, 0, 0, -rake)); }
    put('wood', span(uvs(new THREE.CylinderGeometry(0.003, 0.003, 0.05, 8), 0.3, 1), b, V3(b.x + 0.004, b.y + 0.05, 0))); }

  // quarter galleries: bulges on the hull sides near the stern, painted with the stern's window band
  both('stern', grid(16, 10, (u, v) => { const s = lerp(0.012, 0.1, u), y = lerp(0.098, 0.146, v), d = 0.011 * Math.pow(Math.sin(Math.PI * u), 0.55) * Math.pow(Math.sin(Math.PI * v), 0.7);
    const p = HP(s, y).addScaledVector(HN(s, y), d); return [p.x, p.y, p.z, lerp(0.07, 0.6, u), lerp(0.37, 0.73, v)]; }));
  for (const side of [1, -1]) for (const [y, d] of [[0.097, 0.004], [0.147, 0.005]]) {
    const pts = [], outs = [], ups = [];
    for (let i = 0; i <= 12; i++) { const s = lerp(0.008, 0.104, i / 12), n = HN(s, y, side); pts.push(HP(s, y, side)); outs.push(n); ups.push(Y.clone()); }
    put('wood', sweep(pts, outs, ups, [[0, -0.0018], [d + 0.009, -0.0018], [d + 0.009, 0.0018], [0, 0.0018]]));
  }

  // gun ports with open lids and barrels, in the painted band
  for (const side of [1, -1]) for (const x of [-0.215, -0.15, -0.085, -0.02, 0.045, 0.11, 0.175]) {
    let s = sOf(x, 0.04); const y = WS(s) - 0.013; s = sOf(x, y);
    const F = hullFrame(s, y, side, 0.0003);
    putAt('dark', box(0.0115, 0.0105, 0.0012), F);
    putAt('wale', place(box(0.0152, 0.0018, 0.0022), 0, 0.0062, 0.0004), F); putAt('wale', place(box(0.0152, 0.0018, 0.0022), 0, -0.0062, 0.0004), F);
    putAt('wale', place(box(0.0018, 0.0105, 0.0022), 0.0067, 0, 0.0004), F); putAt('wale', place(box(0.0018, 0.0105, 0.0022), -0.0067, 0, 0.0004), F);
    const ph = 1.1; putAt('paint', place(box(0.0128, 0.0118, 0.0013), 0, 0.007 + Math.cos(ph) * 0.0059, 0.0016 + Math.sin(ph) * 0.0059, ph), F);
    putAt('iron', place(new THREE.CylinderGeometry(0.0019, 0.0025, 0.017, 10).rotateX(Math.PI / 2), 0, -0.0005, 0.006), F);
    putAt('iron', place(new THREE.CylinderGeometry(0.0028, 0.0028, 0.0022, 10).rotateX(Math.PI / 2), 0, -0.0005, 0.0138), F);
  }

  // channels (chainwales) with deadeyes and chain plates. Returns the shroud feet.
  const channel = (mx, side, n, x0, x1) => {
    const yc = TOP(sOf(mx, 0.08)) - 0.011, F = hullFrame(sOf((x0 + x1) / 2, yc), yc, side, 0), feet = [];
    const len = x1 - x0 + 0.012; putAt('wood', place(box(len, 0.0028, 0.0145), 0, 0, 0.0072), F);
    for (let i = 0; i < n; i++) {
      const lx = (side > 0 ? 1 : -1) * (lerp(x0, x1, i / (n - 1)) - (x0 + x1) / 2);
      putAt('dark', place(new THREE.CylinderGeometry(0.0026, 0.0026, 0.0016, 10).rotateX(Math.PI / 2), lx, 0.0048, 0.0128), F);
      putAt('iron', place(box(0.0011, 0.026, 0.0009), lx, -0.011, 0.0006), F);
      feet.push(V3(lx, 0.0075, 0.0128).applyMatrix4(F));
    }
    return feet;
  };
  // ---------------------------------------------------------------- deck fittings
  const XF = 0.19, XM = -0.015, XZ = -0.205;
  const cyl = (r0, r1, h, n = 10, tile = 0.04) => uvs(new THREE.CylinderGeometry(r1, r0, h, n), (TAU * Math.max(r0, r1)) / tile, h / tile);
  // fife rails with belaying pins round the fore and main masts
  for (const mx of [XF, XM]) {
    const y = DM + 0.0145, hx = 0.017, hz = 0.023;
    for (const sx of [-1, 1]) for (const sz of [-1, 1]) put('wood', place(cyl(0.0017, 0.0017, y - DM), mx + sx * hx, DM + (y - DM) / 2, sz * hz));
    for (const sx of [-1, 1]) { put('wood', place(box(0.0042, 0.003, 2 * hz + 0.005), mx + sx * hx, y, 0)); for (let k = 0; k < 7; k++) put('wood', place(cyl(0.0007, 0.0006, 0.0075, 5), mx + sx * hx, y + 0.003, lerp(-hz + 0.004, hz - 0.004, k / 6))); }
    for (const sz of [-1, 1]) put('wood', place(box(2 * hx + 0.005, 0.003, 0.0042), mx, y, sz * hz));
  }
  // capstan with its bars
  { const x = -0.105, y = DM;
    put('wood', place(new THREE.LatheGeometry([V3(0.0001, 0), V3(0.0105, 0), V3(0.008, 0.004), V3(0.0068, 0.01), V3(0.0082, 0.015), V3(0.0118, 0.0165), V3(0.0118, 0.0205), V3(0.0001, 0.0215)].map((p) => new THREE.Vector2(p.x, p.y)), 14), x, y, 0));
    for (let k = 0; k < 6; k++) { const a = (k * TAU) / 6 + 0.3; put('wood', place(box(0.034, 0.0018, 0.0018), x + Math.cos(a) * 0.026, y + 0.0185, Math.sin(a) * 0.026, 0, -a)); }
    put('iron', place(cyl(0.0122, 0.0122, 0.0012, 16), x, y + 0.0172, 0)); }
  // main hatch: a coaming, an open grating and warm light below it
  { const x = 0.035, y = DM, hx = 0.017, hz = 0.021;
    for (const s of [-1, 1]) { put('wood', place(box(0.004, 0.007, 2 * hz + 0.004), x + s * hx, y + 0.0035, 0)); put('wood', place(box(2 * hx, 0.007, 0.004), x, y + 0.0035, s * hz)); }
    put('net', place(planar(new THREE.BoxGeometry(2 * hx - 0.002, 0.0008, 2 * hz - 0.002), 0.012), x, y + 0.0064, 0));
    put('glow', place(box(2 * hx, 0.0005, 2 * hz), x, y + 0.0012, 0)); }
  // the ship's boat on skids across the waist, with thwarts and oars
  { const L = 0.088, B = 0.033, D = 0.013, bx = 0.105, by = DM + 0.019 + D;
    for (const sx of [-0.028, 0.03]) put('wood', place(box(0.004, 0.004, 2 * W(sOf(bx + sx, by), by) - 0.004), bx + sx, by - D - 0.002, 0));
    const hb = (s, v) => (B / 2) * (s > 0.5 ? Math.sqrt(Math.max(0, 1 - ((s - 0.5) / 0.5) ** 2)) : 1 - 0.42 * ((0.5 - s) / 0.5) ** 2) * Math.pow(Math.sin((Math.PI / 2) * v), 0.6);
    const bp = (s, v) => V3(bx + (s - 0.5) * L * (1 - 0.1 * (1 - v)) + (s > 0.5 ? 0.004 * v : 0), by - D * Math.pow(1 - v, 1.4) + 0.003 * ((s - 0.5) * 2) ** 2 * v, hb(s, v));
    both('boat', grid(28, 8, (u, v) => { const p = bp(u, v); return [p.x, p.y, p.z, (p.x - bx) / 0.04, v * 0.4]; }));
    put('boat', grid(8, 6, (u, v) => { const t = u * 2 - 1, p = bp(0, v); return [p.x, p.y, t * p.z, t * 0.3, v * 0.3]; }, true));
    for (const side of [1, -1]) { const pts = []; for (let i = 0; i <= 28; i++) { const p = bp(i / 28, 1); p.z *= side; pts.push(p); } const f = framesAlong(pts, V3(0, side, 0)); put('wood', sweep(pts, f.outs, f.ups, [[-0.0012, -0.0012], [0.0012, -0.0012], [0.0012, 0.0012], [-0.0012, 0.0012]])); }
    for (const s of [0.25, 0.5, 0.72]) { const p = bp(s, 0.75); put('wood', place(box(0.005, 0.0012, 2 * p.z), p.x, p.y, 0)); }
    for (const z of [-0.006, 0.006]) put('spar', span(cyl(0.0008, 0.0008, 0.075, 5, 0.02), V3(bx - 0.036, by - 0.004, z), V3(bx + 0.036, by - 0.002, z * 0.6))); }
  // wheel, binnacle and skylight aft
  { const x = -0.268, y = DQ + 0.021;
    put('wood', place(new THREE.TorusGeometry(0.0145, 0.0013, 6, 32).rotateY(Math.PI / 2), x, y, 0));
    for (let k = 0; k < 8; k++) { const a = (k * TAU) / 8, d = V3(0, Math.cos(a), Math.sin(a)); put('wood', span(cyl(0.0007, 0.0007, 0.021, 5), V3(x, y, 0), V3(x, y, 0).addScaledVector(d, 0.0205))); put('wood', place(new THREE.SphereGeometry(0.0013, 6, 4), x, y + d.y * 0.0208, d.z * 0.0208)); }
    put('iron', place(cyl(0.0028, 0.0028, 0.007, 10).rotateZ(Math.PI / 2), x - 0.002, y, 0));
    put('wood', place(box(0.005, 0.024, 0.006), x - 0.006, DQ + 0.012, 0));
    put('wood', place(cyl(0.0042, 0.0042, 0.034, 12).rotateX(Math.PI / 2), x - 0.006, DQ + 0.008, 0));
    for (const z of [-0.017, 0.017]) put('wood', place(box(0.008, 0.012, 0.003), x - 0.006, DQ + 0.006, z));
    put('wood', place(box(0.009, 0.013, 0.009), -0.238, DQ + 0.0065, 0)); put('glass', place(new THREE.SphereGeometry(0.0034, 10, 6, 0, TAU, 0, Math.PI / 2), -0.238, DQ + 0.013, 0));
    const sx = -0.33; put('wood', place(box(0.026, 0.008, 0.03), sx, DP + 0.004, 0));
    put('glow', place(box(0.022, 0.0006, 0.026), sx, DP + 0.0084, 0)); put('net', place(planar(new THREE.BoxGeometry(0.023, 0.0008, 0.027), 0.01), sx, DP + 0.0092, 0));
    for (const dx of [-0.0118, 0, 0.0118]) put('wood', place(box(0.0022, 0.0024, 0.03), sx + dx, DP + 0.0094, 0)); }
  // doors and lit windows in the deck-break bulkheads, and ladders up to the quarterdeck
  { const door = (x, y, z, h, dir) => { put('dark', place(box(0.0016, h, 0.012), x + dir * 0.0005, y + h / 2, z)); put('iron', place(box(0.0022, 0.0012, 0.009), x + dir * 0.001, y + h * 0.3, z)); put('iron', place(box(0.0022, 0.0012, 0.009), x + dir * 0.001, y + h * 0.75, z)); };
    const win = (x, y, z, dir) => { put('glass', place(box(0.0012, 0.008, 0.009), x + dir * 0.0004, y, z)); put('wood', place(box(0.0022, 0.0016, 0.012), x + dir * 0.001, y + 0.0048, z)); put('wood', place(box(0.0022, 0.0016, 0.012), x + dir * 0.001, y - 0.0048, z)); put('wood', place(box(0.0022, 0.008, 0.0014), x + dir * 0.001, y, z)); };
    const xq = X(SQ, (DM + DQ) / 2); door(xq, DM, 0, 0.026, 1); for (const z of [-0.032, 0.032]) win(xq, DM + 0.019, z, 1);
    const xp = X(SP, (DQ + DP) / 2); door(xp, DQ, 0.02, 0.024, 1); for (const z of [-0.026, -0.006]) win(xp, DQ + 0.017, z, 1); win(xp, DQ + 0.017, 0.042, 1);
    const xf = X(SF, (DM + DF) / 2); door(xf, DM, 0, 0.022, -1);
    for (const s of [-1, 1]) { const z = s * 0.056, a = V3(xq + 0.024, DM, z), b = V3(xq + 0.002, DQ + 0.002, z);
      for (const dz of [-0.005, 0.005]) put('wood', span(box(0.0015, a.distanceTo(b), 0.0012), a.clone().setZ(z + dz), b.clone().setZ(z + dz)));
      for (let k = 1; k < 6; k++) { const p = a.clone().lerp(b, k / 6); put('wood', place(box(0.0028, 0.0009, 0.01), p.x, p.y, z)); } } }
  // bitts and the ship's bell at the forecastle break
  { const xb = X(SF, DF) + 0.006;
    for (const z of [-0.022, 0.022]) put('wood', place(box(0.005, 0.03, 0.005), xb + 0.012, DM + 0.015, z));
    put('wood', place(box(0.004, 0.004, 0.056), xb + 0.012, DM + 0.024, 0));
    for (const z of [-0.008, 0.008]) put('wood', place(box(0.0028, 0.022, 0.0028), xb - 0.001, DF + 0.011, z));
    put('wood', place(box(0.004, 0.003, 0.022), xb - 0.001, DF + 0.0225, 0));
    put('iron', place(new THREE.LatheGeometry([[0.0001, 0.0001], [0.0042, 0], [0.0038, 0.0012], [0.0028, 0.005], [0.0022, 0.0072], [0.0001, 0.0076]].map(([a, b]) => new THREE.Vector2(a, b)), 12), xb - 0.001, DF + 0.012, 0)); }
  // barrels, crates and rope coils
  const barrel = (x, y, z) => {
    const h = 0.014, r = 0.0056, prof = [new THREE.Vector2(0.0001, 0)];
    for (let i = 0; i <= 6; i++) { const t = i / 6; prof.push(new THREE.Vector2(r * (1 - 0.16 * (2 * t - 1) ** 2), t * h)); }
    prof.push(new THREE.Vector2(0.0001, h)); put('wood', place(uvs(new THREE.LatheGeometry(prof, 12), 0.6, 0.3, true), x, y, z));
    for (const t of [0.22, 0.78]) put('iron', place(new THREE.TorusGeometry(r * (1 - 0.16 * (2 * t - 1) ** 2) + 0.0002, 0.0005, 4, 14).rotateX(Math.PI / 2), x, y + t * h, z)); };
  barrel(0.03, DM, 0.064); barrel(0.044, DM, 0.067); barrel(0.037, DM + 0.014, 0.0655); barrel(-0.07, DM, -0.068); barrel(0.265, DF, 0.045); barrel(-0.3, DQ, -0.052);
  for (const [x, z, a] of [[-0.06, -0.07, 0.2], [-0.052, -0.056, -0.15], [0.275, -0.04, 0.4]]) put('wood', place(box(0.011, 0.009, 0.011, 0.03), x, (x > 0.2 ? DF : DM) + 0.0045, z, 0, a));
  for (const [x, z, y] of [[-0.13, 0.05, DM], [-0.09, -0.04, DM], [-0.29, 0.03, DQ], [0.25, 0.0, DF], [0.165, -0.055, DM]]) {
    put('coil', place(new THREE.TorusGeometry(0.0058, 0.0012, 4, 16).rotateX(Math.PI / 2), x, y + 0.0012, z)); put('coil', place(new THREE.TorusGeometry(0.0042, 0.0012, 4, 14).rotateX(Math.PI / 2), x, y + 0.0028, z)); }
  // quarterdeck carronades on wooden slides
  for (const side of [1, -1]) for (const x of [-0.222, -0.29]) {
    const y = x < -0.27 ? (sOf(x, DQ) < SP ? DP : DQ) : DQ, z = side * (W(sOf(x, y + 0.01), y + 0.01) - 0.016);
    put('wood', place(box(0.012, 0.004, 0.014), x, y + 0.002, z)); put('iron', place(cyl(0.0034, 0.0028, 0.013, 10).rotateX(side * Math.PI / 2), x, y + 0.0075, z + side * 0.004)); }
  // lanterns
  const lanterns = [];
  const lantern = (p, s) => {
    put('iron', place(cyl(0.0034 * s, 0.0034 * s, 0.0014 * s, 8), p.x, p.y - 0.004 * s, p.z));
    put('glass', place(cyl(0.0029 * s, 0.0029 * s, 0.0066 * s, 8), p.x, p.y, p.z));
    for (let k = 0; k < 4; k++) put('iron', place(box(0.0007 * s, 0.0068 * s, 0.0007 * s), p.x + Math.cos((k * TAU) / 4) * 0.003 * s, p.y, p.z + Math.sin((k * TAU) / 4) * 0.003 * s));
    put('iron', place(new THREE.ConeGeometry(0.0039 * s, 0.0034 * s, 8), p.x, p.y + 0.0049 * s, p.z));
    put('iron', place(new THREE.TorusGeometry(0.0012 * s, 0.0003 * s, 4, 8), p.x, p.y + 0.0076 * s, p.z));
    lanterns.push(p);
  };
  { const xs = XS(T0) - bulge(T0) * 0.2;
    for (const z of [-1, 1]) lantern(V3(xs + 0.004, T0 + 0.011, z * (W(0, T0) - 0.006)), 1.25);
    const base = V3(XS(T0) - 0.006, T0 + 0.004, 0), tip = V3(XS(T0) - 0.022, T0 + 0.034, 0);
    put('iron', span(cyl(0.0011, 0.0009, base.distanceTo(tip), 6), base, tip)); lantern(tip.clone().add(V3(0, -0.009, 0)), 1.9); }
  // catheads and anchors at the bow
  for (const side of [1, -1]) {
    const x = 0.292, s = sOf(x, 0.095), y = TOP(s) - 0.002, w = W(s, y), a = V3(x - 0.008, y, side * (w - 0.012)), b = V3(x + 0.004, y + 0.004, side * (w + 0.02));
    put('wood', span(box(0.0055, a.distanceTo(b), 0.0055), a, b));
    const ys = 0.012, ya = y - 0.006, za = side * (W(sOf(x + 0.004, ys + 0.03), ys + 0.03) + 0.008), xa = x + 0.006;
    put('iron', span(cyl(0.0014, 0.0014, ya - ys, 6), V3(xa, ys, za), V3(xa, ya, za)));
    put('wood', place(box(0.003, 0.003, 0.034), xa, ya - 0.002, za));
    put('iron', place(new THREE.TorusGeometry(0.0115, 0.0016, 5, 14, Math.PI * 0.85).rotateZ(Math.PI * 1.075), xa, ys + 0.0115, za));
    for (const sg of [-1, 1]) put('iron', place(box(0.0055, 0.0075, 0.0012), xa + sg * 0.0112 * Math.cos(Math.PI * 0.1), ys + 0.0115 + 0.0112 * Math.sin(Math.PI * 0.1) - 0.002, za, 0, 0, sg * 0.5));
    put('iron', place(new THREE.TorusGeometry(0.0026, 0.0006, 4, 10), xa, ya + 0.003, za));
  }
  // ---------------------------------------------------------------- masts, tops and yards
  const rp = [], rn = [], ri = [];
  // rigging: thin four-sided ropes merged into one mesh
  const line = (a, b, r = 0.00065) => {
    const d = V3().subVectors(b, a).normalize(), h = Math.abs(d.y) < 0.9 ? Y : V3(1, 0, 0);
    const p = V3().crossVectors(d, h).normalize(), q = V3().crossVectors(d, p), base = rp.length / 3;
    for (const E of [a, b]) for (let k = 0; k < 4; k++) { const c = Math.cos((k * Math.PI) / 2), s = Math.sin((k * Math.PI) / 2), n = V3().addScaledVector(p, c).addScaledVector(q, s); rp.push(E.x + n.x * r, E.y + n.y * r, E.z + n.z * r); rn.push(n.x, n.y, n.z); }
    for (let k = 0; k < 4; k++) { const k1 = (k + 1) % 4; ri.push(base + k, base + k1, base + 4 + k, base + k1, base + 4 + k1, base + 4 + k); }
  };
  const rope = (a, b, sag = 0, r = 0.00065, n = 6) => { let prev = a; for (let i = 1; i <= n; i++) { const t = i / n, p = a.clone().lerp(b, t); p.y -= sag * 4 * t * (1 - t); line(prev, p, r); prev = p; } };

  const BRACE = 0.08;
  const MASTS = [
    { x: XF, segs: [[DM - 0.04, 0.33, 0.0082, 0.0068], [0.282, 0.49, 0.0052, 0.0038], [0.46, 0.625, 0.0029, 0.0016]], top: 0.302, cross: 0.468, tr: 0.038, yards: [[0.28, 0.14], [0.436, 0.108], [0.572, 0.074]], n: 5 },
    { x: XM, segs: [[DM - 0.04, 0.356, 0.0088, 0.0072], [0.305, 0.53, 0.0056, 0.004], [0.5, 0.682, 0.003, 0.0016]], top: 0.327, cross: 0.507, tr: 0.042, yards: [[0.305, 0.15], [0.47, 0.118], [0.615, 0.08]], n: 5 },
    { x: XZ, segs: [[DQ - 0.03, 0.34, 0.0068, 0.0056], [0.3, 0.5, 0.0044, 0.0032], [0.478, 0.545, 0.0025, 0.0015]], top: 0.318, cross: 0.488, tr: 0.032, yards: [[0.298, 0.105], [0.455, 0.078]], n: 4 },
  ];
  const OFF = [0, 0.0105, 0.0175];
  const sails = [], ST = 0.11;
  const cloth = (mat, nu, nv, fn, uvf) => {
    const g = grid(nu, nv, (u, v) => { const p = fn(u, v, 0), w = uvf(u, v, p); return [p.x, p.y, p.z, w[0], w[1]]; });
    const o = addMesh(g, mat); o.frustumCulled = false; sails.push({ g, fn, nu, nv }); return o;
  };
  const breath = (t, ph) => 1 + 0.14 * Math.sin(TAU * (2 * t) / LOOP + ph) + 0.06 * Math.sin(TAU * (5 * t) / LOOP + 2 * ph);
  for (const [mi, m] of MASTS.entries()) {
    const segX = (k) => m.x + OFF[k];
    m.segs.forEach(([y0, y1, r0, r1], k) => { spar(V3(segX(k), y0, 0), V3(segX(k), y1, 0), r0, r1, 12); });
    // iron hoops on the lower mast, a cap at each masthead and a truck on top
    for (let y = m.segs[0][0] + 0.07; y < m.top - 0.03; y += 0.045) put('iron', place(new THREE.TorusGeometry(m.segs[0][2] * 0.95, 0.0006, 4, 12).rotateX(Math.PI / 2), m.x, y, 0));
    put('wood', place(box(0.02, 0.0045, 0.011), m.x + 0.005, m.segs[0][1] - 0.002, 0));
    put('wood', place(box(0.015, 0.0035, 0.0075), m.x + 0.014, m.segs[1][1] - 0.002, 0));
    put('wood', place(cyl(0.0024, 0.0024, 0.0022, 10), segX(2), m.segs[2][1] + 0.001, 0));
    // the top: a platform with a rim, on trestletrees
    put('wood', place(planar(new THREE.CylinderGeometry(1, 1, 0.0026, 22).scale(m.tr * 0.72, 1, m.tr), 0.04), m.x - 0.004, m.top, 0));
    put('wood', place(new THREE.TorusGeometry(m.tr, 0.0012, 4, 30).rotateX(Math.PI / 2).scale(0.72, 1, 1), m.x - 0.004, m.top + 0.0018, 0));
    for (const z of [-0.006, 0.006]) put('wood', place(box(m.tr * 1.4, 0.003, 0.0025), m.x - 0.004, m.top - 0.0028, z));
    // crosstrees at the topmast head
    put('wood', place(box(0.003, 0.0022, 0.052), segX(1), m.cross, 0)); put('wood', place(box(0.003, 0.0022, 0.046), segX(1) + 0.008, m.cross, 0));
    // yards and footropes, braced round a little
    const F = new THREE.Matrix4().makeBasis(V3(Math.cos(BRACE), 0, -Math.sin(BRACE)), Y, V3(Math.sin(BRACE), 0, Math.cos(BRACE))).setPosition(m.x, 0, 0);
    m.F = F; m.arms = [];
    m.yards.forEach(([y, L], k) => {
      const r = (L / 0.15) * 0.0042, xy = OFF[k] + m.segs[k][2] * 0.8 + r + 0.001;
      for (const s of [-1, 1]) {
        const c = V3(xy, y, 0).applyMatrix4(F), e = V3(xy, y, s * L).applyMatrix4(F);
        spar(c, e, r, r * 0.42, 8); line(V3(xy - 0.0015, y - 0.0018, s * L * 0.08).applyMatrix4(F), V3(xy - 0.0015, y - 0.0018, s * L * 0.99).applyMatrix4(F), 0.0007);
        rope(V3(xy + 0.002, y - 0.002, s * L * 0.1).applyMatrix4(F), V3(xy + 0.002, y - 0.002, s * L * 0.97).applyMatrix4(F), 0.007, 0.0005, 6);
      }
      m.arms.push((s) => V3(xy, y, s * L * 0.95).applyMatrix4(F));
      // lifts up to the masthead above
      for (const s of [-1, 1]) line(V3(xy, y, s * L * 0.95).applyMatrix4(F), V3(segX(k) + 0.002, (k === 0 ? m.top : k === 1 ? m.cross : m.segs[2][1]) + 0.004, 0), 0.0005);
    });
    // square sails, bellied toward the bow
    const yd = m.yards;
    for (let k = mi === 2 ? 1 : 0; k < yd.length; k++) {
      const [yT, hT0] = yd[k], hT = hT0 * 0.96, xT = OFF[k] + m.segs[k][2] * 0.8 + (hT0 / 0.15) * 0.0042 * 2 + 0.003;
      const yB = k === 0 ? (mi === 0 ? 0.108 : 0.112) : yd[k - 1][0] + 0.006, hB = k === 0 ? hT0 * 1.03 : yd[k - 1][1] * 0.95;
      const D = k === 0 ? 0.04 : k === 1 ? 0.034 : 0.024, ph = mi * 1.7 + k * 0.9;
      const fn = (u, v, t) => {
        const zz = u * 2 - 1, env = 1 - zz * zz, half = lerp(hT, hB, v);
        const b = D * breath(t, ph) * Math.pow(env, 0.85) * Math.sin(Math.PI * 0.8 * v);
        const rip = 0.0032 * Math.sin((TAU * 12 * t) / LOOP - v * 7 + zz * 2 + ph) * env * v;
        return V3(xT + b + rip, lerp(yT - 0.003, yB, v) + 0.012 * env * v * v - b * 0.2 * v, zz * half * (1 - 0.05 * env * (b / D))).applyMatrix4(F);
      };
      cloth(M.sail, 22, 16, fn, (u, v) => [((u * 2 - 1) * lerp(hT, hB, v)) / ST, lerp(yT, yB, v) / ST]);
      if (k === 0) for (const s of [-1, 1]) { const c = fn(s > 0 ? 1 : 0, 1, 0), xh = m.x - 0.07, sh = sOf(xh, 0.09); rope(c, V3(xh, TOP(sh), s * W(sh, TOP(sh))), 0.004, 0.0006); }
    }
    // shrouds with ratlines, futtock shrouds, topmast shrouds and backstays
    for (const side of [1, -1]) {
      const feet = channel(m.x, side, m.n, m.x - 0.052, m.x + 0.006), head = V3(m.x + 0.001, m.top - 0.004, side * 0.0085);
      feet.forEach((f) => line(f, head, 0.0007));
      const at = (f, h, y) => f.clone().lerp(h, (y - f.y) / (h.y - f.y));
      for (let y = feet[0].y + 0.009; y < m.top - 0.022; y += 0.0095) for (let i = 0; i < feet.length - 1; i++) line(at(feet[i], head, y), at(feet[i + 1], head, y), 0.0004);
      const tf = [0, 1, 2].map((i) => V3(m.x - 0.016 + i * 0.011, m.top + 0.002, side * (m.tr - 0.004))), th = V3(segX(1), m.cross - 0.004, side * 0.006);
      tf.forEach((f) => { line(f, th, 0.0006); line(f, V3(m.x, m.top - 0.028, side * 0.008), 0.0005); });
      for (let y = m.top + 0.01; y < m.cross - 0.03; y += 0.0095) for (let i = 0; i < 2; i++) line(at(tf[i], th, y), at(tf[i + 1], th, y), 0.00035);
      line(V3(segX(1), m.cross, side * 0.024), V3(segX(2), m.segs[2][1] - 0.025, side * 0.004), 0.0005);
      for (const [hy, dx, k] of [[m.cross - 0.002, 0.08, 1], [m.segs[2][1] - 0.02, 0.105, 2]]) { const xb = m.x - dx, sb = sOf(xb, 0.09), yb = TOP(sb) - 0.008; line(V3(segX(k), hy, side * 0.006), V3(xb, yb, side * (W(sb, yb) + 0.006)), 0.0006); }
    }
  }
  // mizzen spanker gear: boom and gaff
  const bt = V3(XZ - 0.006, 0.168, 0), be = V3(XZ - 0.245, 0.163, 0), gt = V3(XZ - 0.006, 0.292, 0), ge = V3(XZ - 0.165, 0.356, 0);
  spar(bt, be, 0.0036, 0.0026, 8); spar(gt, ge, 0.003, 0.002, 8);
  // bowsprit, jibboom and dolphin striker
  const bs0 = V3(0.305, 0.073, 0), bs1 = V3(0.474, 0.135, 0), jb0 = V3(0.43, 0.127, 0), jb1 = V3(0.545, 0.17, 0), ds = V3(0.47, 0.1, 0);
  spar(bs0, bs1, 0.0075, 0.0052, 12); spar(jb0.clone().add(V3(0, 0.006, 0)), jb1, 0.0036, 0.0022, 8); spar(bs1.clone().add(V3(0, -0.003, 0)), ds, 0.0018, 0.0014, 6);
  put('wood', place(box(0.008, 0.016, 0.011), bs1.x - 0.002, bs1.y + 0.003, 0, 0, 0, -0.35));
  const onBs = (t) => bs0.clone().lerp(bs1, t);
  // stays
  const fT = (k) => V3(XF + OFF[k], [MASTS[0].top, MASTS[0].cross, MASTS[0].segs[2][1] - 0.02][k] + 0.001, 0);
  const mT = (k) => V3(XM + OFF[k], [MASTS[1].top, MASTS[1].cross, MASTS[1].segs[2][1] - 0.02][k] + 0.001, 0);
  const zT = (k) => V3(XZ + OFF[k], [MASTS[2].top, MASTS[2].cross][k] + 0.001, 0);
  line(fT(0), onBs(0.45), 0.0011); line(fT(1), bs1, 0.0008); line(fT(1), jb1, 0.0007); line(fT(2), jb1, 0.0006);
  line(mT(0), V3(XF - 0.009, DM + 0.012, 0.002), 0.0012); line(mT(0).add(V3(0, -0.006, 0)), V3(XF - 0.009, DM + 0.012, -0.002), 0.0012);
  line(mT(1), fT(0), 0.0008); line(mT(2), fT(1), 0.0006);
  line(zT(0), V3(XM - 0.009, DM + 0.05, 0), 0.0009); line(zT(1), mT(0), 0.0006);
  // bobstays, martingale and bowsprit shrouds
  line(onBs(0.65), V3(XB(0.008), 0.008, 0), 0.0009); line(onBs(0.85), V3(XB(0.03), 0.03, 0), 0.0009);
  line(jb1, ds, 0.0006); line(ds, V3(XB(0.05), 0.05, 0), 0.0006);
  for (const s of [-1, 1]) line(onBs(0.55), HP(sOf(0.3, 0.06), 0.06, s), 0.0007);
  // braces: fore yards lead aft to the main mast, main yards to the mizzen and the quarterdeck rail
  for (const s of [-1, 1]) {
    const [fa, ma, za] = [MASTS[0].arms, MASTS[1].arms, MASTS[2].arms];
    rope(fa[0](s), V3(XM + 0.006, 0.25, s * 0.01), 0.006); rope(fa[1](s), V3(XM + 0.012, 0.42, s * 0.006), 0.005); rope(fa[2](s), V3(XM + 0.018, 0.56, s * 0.004), 0.004);
    { const sb = 0.16, yb = TOP(sb); rope(ma[0](s), V3(X(sb, yb), yb, s * W(sb, yb)), 0.008); }
    rope(ma[1](s), V3(XZ, MASTS[2].top + 0.004, s * 0.02), 0.006); rope(ma[2](s), V3(XZ + OFF[1], MASTS[2].cross, s * 0.006), 0.005);
    rope(za[0](s), V3(XM - 0.03, 0.2, s * 0.05), 0.005); rope(za[1](s), V3(XM - 0.02, MASTS[1].top + 0.004, s * 0.03), 0.005);
  }
  // the bowsprit net between the bowsprit and the catheads
  for (const s of [-1, 1]) {
    const A = onBs(0.18).add(V3(0, -0.004, 0)), B = onBs(0.62).add(V3(0, -0.004, 0)), C = V3(0.296, TOP(0.92) - 0.004, s * (W(0.92, TOP(0.92)) + 0.012));
    put('net', grid(10, 6, (u, v) => { const p = A.clone().lerp(B, u).lerp(C, v * (1 - u)); p.y -= 0.006 * Math.sin(Math.PI * u) * Math.sin(Math.PI * v); return [p.x, p.y, p.z, p.x / 0.018, p.z / 0.018]; }));
  }

  // ---------------------------------------------------------------- fore-and-aft sails, bellied to leeward (+z)
  const triSail = (tack, head, clew, D, ph) => (u, v, t) => {
    const p = tack.clone().lerp(head, u).addScaledVector(V3().subVectors(clew, tack), v * (1 - u));
    const env = Math.sin(Math.PI * v * 0.85) * Math.pow(1 - u, 0.5) * (0.35 + 0.65 * smooth(0, 0.3, u));
    p.z += D * breath(t, ph) * env + 0.0015 * Math.sin((TAU * 12 * t) / LOOP - u * 6 + ph) * v; return p;
  };
  const flatUV = (u, v, p) => [p.x / ST, p.y / ST];
  const jib = (stay0, stay1, a, b, clew, D, ph) => { const f = triSail(stay0.clone().lerp(stay1, a), stay0.clone().lerp(stay1, b), clew, D, ph); cloth(M.sail, 16, 12, f, flatUV); return f; };
  const j1 = jib(bs1, fT(1), 0.05, 0.7, V3(0.335, 0.142, 0), 0.02, 0.3);
  const j2 = jib(jb1, fT(1), 0.12, 0.66, V3(0.392, 0.17, 0), 0.022, 1.1);
  const j3 = jib(jb1, fT(2), 0.03, 0.6, V3(0.445, 0.205, 0), 0.02, 2.0);
  const ss = jib(fT(0), mT(1), 0.08, 0.8, V3(XM + 0.055, 0.335, 0), 0.022, 2.6);
  for (const [f, x] of [[j1, 0.33], [j2, 0.36], [j3, 0.4]]) { const c = f(0, 1, 0), sx = sOf(x, 0.09); for (const s of [-1, 1]) rope(c, HP(sx, TOP(sx), s), 0.004, 0.0005); }
  rope(ss(0, 1, 0), V3(XM + 0.004, 0.25, 0), 0.003, 0.0005);
  const spk = (u, v, t) => {
    const tk = V3(XZ - 0.009, 0.172, 0), th = V3(XZ - 0.009, 0.29, 0), pk = V3(XZ - 0.158, 0.352, 0), cl = V3(XZ - 0.228, 0.168, 0);
    const p = tk.clone().lerp(th, u).lerp(cl.clone().lerp(pk, u), v);
    p.z += 0.026 * breath(t, 4.1) * Math.sin(Math.PI * v * 0.85) * (0.4 + 0.6 * Math.sin(Math.PI * u)) + 0.0015 * Math.sin((TAU * 12 * t) / LOOP - v * 6 + 1) * v; return p;
  };
  cloth(M.sail, 18, 14, spk, flatUV);
  { const c = spk(0, 1, 0), pk = spk(1, 1, 0); rope(c, V3(XS(T0) + 0.004, T0 + 0.003, 0), 0.004, 0.0006); line(pk, zT(1), 0.0006); line(spk(1, 0.55, 0), V3(XZ + OFF[1], MASTS[2].cross - 0.03, 0), 0.0005);
    for (const s of [-1, 1]) rope(pk, V3(XS(T0) + 0.006, T0 + 0.002, s * (W(0, T0) - 0.004)), 0.01, 0.0005); }

  // ---------------------------------------------------------------- flag and pennant, streaming toward the bow
  const pennant = (x, y, L, H, ph) => (u, v, t) => {
    const w = Math.sin(TAU * (1.4 * u - (12 * t) / LOOP) + ph) * (0.15 + u) * 0.012;
    return V3(x + u * L * (1 - 0.04 * Math.abs(w) / 0.012), y - v * H * (1 - 0.82 * u) - 0.012 * u * u + 0.004 * Math.sin(TAU * (2.1 * u - (12 * t) / LOOP)) * u, w);
  };
  const pn = pennant(XM + OFF[2] + 0.002, MASTS[1].segs[2][1] - 0.004, 0.15, 0.011, 0);
  cloth(M.flag, 30, 2, pn, (u, v) => [u * 3, v * 0.25]);
  const fg = (u, v, t) => {
    const x = XZ + OFF[2] + 0.002, y = MASTS[2].segs[2][1] - 0.005, w = Math.sin(TAU * (1.1 * u - (12 * t) / LOOP) + 0.7) * u * 0.009;
    return V3(x + u * 0.06, y - v * 0.038 - 0.004 * u * u + 0.003 * Math.sin(TAU * (1.5 * u - (12 * t) / LOOP)) * u, w + 0.004 * Math.sin(TAU * (0.8 * v - (12 * t) / LOOP)) * u);
  };
  cloth(M.flag, 20, 12, fg, (u, v) => [u * 1.2, v * 0.8]);
  const pf = pennant(XF + OFF[2] + 0.002, MASTS[0].segs[2][1] - 0.004, 0.09, 0.008, 1.3);
  cloth(M.flag, 20, 2, pf, (u, v) => [u * 2, v * 0.2]);

  // a lantern hung at the back of the main top
  lantern(V3(XM - 0.036, MASTS[1].top + 0.012, 0), 1.3);

  // ---------------------------------------------------------------- merge the static parts, one mesh per material
  const extra = { boat: std(T, 'hullwood', { color: lift(2.1, 1.75, 1.4), roughness: 0.7, side: THREE.DoubleSide }), coil: M.rope };
  for (const [k, list] of Object.entries(parts)) { const g = mergeGeometries(list, false); if (g) addMesh(g, M[k] ?? extra[k]); else console.warn('ship: could not merge', k); }
  const rg = new THREE.BufferGeometry();
  rg.setAttribute('position', new THREE.Float32BufferAttribute(rp, 3)); rg.setAttribute('normal', new THREE.Float32BufferAttribute(rn, 3)); rg.setIndex(ri);
  addMesh(rg, M.rope);

  // two small warm lights: the stern lanterns and the main-top lantern
  const sternLight = new THREE.PointLight(0xffa04a, 0.006, 0.4, 2); sternLight.position.set(XS(T0) - 0.028, T0 + 0.025, 0);
  const topLight = new THREE.PointLight(0xffa04a, 0.006, 0.4, 2); topLight.position.set(XM - 0.036, MASTS[1].top + 0.014, 0);
  group.add(sternLight, topLight);

  let beam = 0; for (let i = 0; i <= 100; i++) beam = Math.max(beam, 2 * W(i / 100, 0));
  const length = XB(0) - XS(0);
  const update = (t) => {
    for (const s of sails) {
      const a = s.g.attributes.position;
      for (let j = 0, k = 0; j <= s.nv; j++) for (let i = 0; i <= s.nu; i++, k++) { const p = s.fn(i / s.nu, j / s.nv, t); a.setXYZ(k, p.x, p.y, p.z); }
      a.needsUpdate = true; s.g.computeVertexNormals();
    }
    const f = 1 + 0.07 * Math.sin((TAU * 17 * t) / LOOP) + 0.05 * Math.sin((TAU * 29 * t) / LOOP + 1);
    M.glass.emissiveIntensity = 3.4 * f; sternLight.intensity = 0.006 * f; topLight.intensity = 0.006 * f;
  };
  update(0);
  return { group, update, length, beam };

  function spar(a, b, r0, r1, n = 10) { const l = a.distanceTo(b); return put('spar', span(uvs(new THREE.CylinderGeometry(r1, r0, l, n, 1), l / 0.25, (TAU * r0) / 0.03, true), a, b)); }
}
