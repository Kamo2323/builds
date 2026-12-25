import * as THREE from 'three';
export const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
export const mulberry = s => () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
export const lerp = (a, b, t) => a + (b - a) * t, clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const ss = (a, b, x) => { x = clamp((x - a) / (b - a)); return x * x * (3 - 2 * x); };
export const TAU = Math.PI * 2;
export function mtx(p = [0, 0, 0], r = [0, 0, 0], s = 1) {
  const S = Array.isArray(s) ? V(...s) : V(s, s, s);
  return new THREE.Matrix4().compose(p.isVector3 ? p : V(...p), r.isQuaternion ? r : new THREE.Quaternion().setFromEuler(new THREE.Euler(...r)), S);
}
const colc = new THREE.Color();
/** Merges many parts into one mesh per material, keeping each part's local coordinates for procedural shading. */
export class Builder {
  constructor() { this.m = new Map(); this.inst = []; this.stack = [new THREE.Matrix4()]; }
  get top() { return this.stack[this.stack.length - 1]; }
  push(m) { this.stack.push(this.top.clone().multiply(m)); return this; }
  pop() { this.stack.pop(); return this; }
  with(m, f) { this.push(m); f(this); this.pop(); return this; }
  add(mat, geo, m, { tint = 0xffffff, seed = 0 } = {}) {
    if (!this.m.has(mat)) this.m.set(mat, []);
    const M = m ? this.top.clone().multiply(m) : this.top.clone();
    this.m.get(mat).push({ geo, M, tint: colc.set(tint).toArray(), seed });
    return this;
  }
  instance(mat, geo, list, opt = {}) { this.inst.push({ mat, geo, list: list.map(l => ({ ...l, m: this.top.clone().multiply(l.m) })), opt }); return this; }
  build(group, { cast = true, layer = 0 } = {}) {
    let tris = 0;
    for (const [mat, parts] of this.m) {
      let nv = 0, ni = 0; for (const p of parts) { nv += p.geo.attributes.position.count; ni += p.geo.index ? p.geo.index.count : p.geo.attributes.position.count; }
      const pos = new Float32Array(nv * 3), nor = new Float32Array(nv * 3), lp = new Float32Array(nv * 3), ti = new Float32Array(nv * 3), sd = new Float32Array(nv), uv = new Float32Array(nv * 2), idx = new Uint32Array(ni);
      let o = 0, io = 0; const v = V(), nm = new THREE.Matrix3();
      for (const { geo, M, tint, seed } of parts) {
        const P = geo.attributes.position, N = geo.attributes.normal, UV = geo.attributes.uv, L = geo.attributes.lp, T = geo.attributes.tint, n = P.count; nm.getNormalMatrix(M); const flip = M.determinant() < 0;
        for (let i = 0; i < n; i++) {
          v.fromBufferAttribute(P, i); const k = (o + i) * 3;
          if (L) { lp[k] = L.getX(i); lp[k + 1] = L.getY(i); lp[k + 2] = L.getZ(i); } else { lp[k] = v.x; lp[k + 1] = v.y; lp[k + 2] = v.z; }
          v.applyMatrix4(M); pos[k] = v.x; pos[k + 1] = v.y; pos[k + 2] = v.z;
          v.fromBufferAttribute(N, i).applyMatrix3(nm).normalize(); nor[k] = v.x; nor[k + 1] = v.y; nor[k + 2] = v.z;
          ti[k] = tint[0] * (T ? T.getX(i) : 1); ti[k + 1] = tint[1] * (T ? T.getY(i) : 1); ti[k + 2] = tint[2] * (T ? T.getZ(i) : 1); sd[o + i] = seed; if (UV) { uv[(o + i) * 2] = UV.getX(i); uv[(o + i) * 2 + 1] = UV.getY(i); }
        }
        const I = geo.index, c = I ? I.count : n;
        for (let i = 0; i < c; i += 3) { const a = I ? I.getX(i) : i, b = I ? I.getX(i + 1) : i + 1, d = I ? I.getX(i + 2) : i + 2; idx[io++] = o + a; idx[io++] = o + (flip ? d : b); idx[io++] = o + (flip ? b : d); }
        o += n;
      }
      const g = new THREE.BufferGeometry(); const A = (n, a, s) => g.setAttribute(n, new THREE.BufferAttribute(a, s));
      A('position', pos, 3); A('normal', nor, 3); A('lp', lp, 3); A('tint', ti, 3); A('seed', sd, 1); A('uv', uv, 2); g.setIndex(new THREE.BufferAttribute(idx, 1));
      group.add(fin(new THREE.Mesh(g, mat), mat, cast, layer)); tris += ni / 3;
    }
    for (const { mat, geo, list, opt } of this.inst) {
      if (!list.length) continue;
      const g = geo.clone(); if (!g.attributes.lp) g.setAttribute('lp', geo.attributes.position.clone());
      const ti = new Float32Array(list.length * 3), sd = new Float32Array(list.length);
      const me = new THREE.InstancedMesh(g, mat, list.length);
      list.forEach((l, i) => { me.setMatrixAt(i, l.m); colc.set(l.tint ?? 0xffffff).toArray(ti, i * 3); sd[i] = l.seed ?? Math.random(); });
      g.setAttribute('tint', new THREE.InstancedBufferAttribute(ti, 3)); g.setAttribute('seed', new THREE.InstancedBufferAttribute(sd, 1));
      me.frustumCulled = false; group.add(fin(me, mat, opt.cast ?? cast, opt.layer ?? layer)); if (opt.name) me.name = opt.name; tris += (g.index ? g.index.count : g.attributes.position.count) / 3 * list.length;
    }
    this.m.clear(); this.inst = []; group.userData.tris = (group.userData.tris || 0) + tris; return group;
  }
}
function fin(m, mat, cast, layer) { m.castShadow = cast; m.receiveShadow = true; m.layers.set(layer); if (mat.userData.depth) { m.customDepthMaterial = mat.userData.depth; m.customDistanceMaterial = mat.userData.dist; } return m; }

// ---- shapes
const cache = new Map(); const C = (k, f) => { if (!cache.has(k)) cache.set(k, f()); return cache.get(k); };
export const box = (w, h, d) => C(`b${w},${h},${d}`, () => new THREE.BoxGeometry(w, h, d));
/** Box with rounded edges. */
export const rbox = (w, h, d, r = .02, s = 3) => C(`r${w},${h},${d},${r},${s}`, () => {
  const n = s * 2 + 1, g = new THREE.BoxGeometry(1, 1, 1, n, n, n), P = g.attributes.position, N = g.attributes.normal, v = V(), c = V(), hx = w / 2, hy = h / 2, hz = d / 2; r = Math.min(r, hx, hy, hz);
  const q = x => { const k = Math.round((x + .5) * n); return k <= s ? [-1, (k / s)] : [1, (n - k) / s]; }; // 0 at face edge, 1 at corner start
  for (let i = 0; i < P.count; i++) { v.fromBufferAttribute(P, i); const a = [v.x, v.y, v.z].map(q), H = [hx, hy, hz]; const e = a.map(([sg, t], k) => sg * (H[k] - r)); const dir = a.map(([sg, t]) => sg * Math.tan((1 - t) * Math.PI / 4)); 
    c.set(dir[0], dir[1], dir[2]); if (c.lengthSq() < 1e-9) c.set(0, 1, 0); c.normalize(); P.setXYZ(i, e[0] + c.x * r, e[1] + c.y * r, e[2] + c.z * r); N.setXYZ(i, c.x, c.y, c.z); }
  return g; });
export const cyl = (r0, r1, h, n = 24, open = false) => C(`c${r0},${r1},${h},${n},${open}`, () => new THREE.CylinderGeometry(r1, r0, h, n, 1, open));
export const sph = (r, n = 24, m = 16) => C(`s${r},${n},${m}`, () => new THREE.SphereGeometry(r, n, m));
export const torus = (R, r, n = 48, m = 12, arc = TAU) => C(`t${R},${r},${n},${m},${arc}`, () => new THREE.TorusGeometry(R, r, m, n, arc));
export const lathe = (pts, n = 48) => new THREE.LatheGeometry(pts.map(p => new THREE.Vector2(Math.max(p[0], 1e-5), p[1])), n);
/** Smooth lathe through control points. */
export const slathe = (pts, n = 48, k = 48) => { const c = new THREE.SplineCurve(pts.map(p => new THREE.Vector2(Math.max(p[0], 1e-5), p[1]))); return new THREE.LatheGeometry(c.getPoints(k), n); };
export const tube = (pts, r, n = 32, m = 8, closed = false) => new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts.map(p => p.isVector3 ? p : V(...p)), closed), n, r, m, closed);
/** Tube with radius function. */
export function vtube(curve, rf, n = 32, m = 8) { const g = new THREE.TubeGeometry(curve, n, 1, m, false), P = g.attributes.position, N = g.attributes.normal, c = V(); for (let i = 0; i <= n; i++) { curve.getPointAt(i / n, c); const r = rf(i / n); for (let j = 0; j <= m; j++) { const k = i * (m + 1) + j; P.setXYZ(k, c.x + N.getX(k) * r, c.y + N.getY(k) * r, c.z + N.getZ(k) * r); } } return g; }
/** Surface from f(u,v)->[x,y,z], normals by finite difference of the mesh. */
export function para(f, nu, nv) {
  const p = [], uv = [], id = []; for (let j = 0; j <= nv; j++) for (let i = 0; i <= nu; i++) { const a = f(i / nu, j / nv); p.push(a[0], a[1], a[2]); uv.push(i / nu, j / nv); }
  for (let j = 0; j < nv; j++) for (let i = 0; i < nu; i++) { const a = j * (nu + 1) + i, b = a + 1, c = a + nu + 1, d = c + 1; id.push(a, b, d, a, d, c); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setIndex(id); g.computeVertexNormals(); return g; }
export const extrude = (shape, d, bevel = 0, seg = 2, cs = 16) => { const g = new THREE.ExtrudeGeometry(shape, { depth: d, bevelEnabled: bevel > 0, bevelSize: bevel, bevelThickness: bevel, bevelSegments: seg, curveSegments: cs }); return g; };
export function shape(pts, holes = []) { const s = new THREE.Shape(pts.map(p => new THREE.Vector2(p[0], p[1]))); for (const h of holes) s.holes.push(new THREE.Path(h.map(p => new THREE.Vector2(p[0], p[1])))); return s; }
export const archPts = (w, h, r = w / 2, n = 20, x0 = 0, y0 = 0) => { const a = [[x0 - w / 2, y0], [x0 + w / 2, y0], [x0 + w / 2, y0 + h - r]]; for (let i = 1; i < n; i++) { const t = i / n * Math.PI; a.push([x0 + Math.cos(t) * w / 2, y0 + h - r + Math.sin(t) * r]); } a.push([x0 - w / 2, y0 + h - r]); return a; };
/** Vertex-displaces a geometry in place and refreshes normals. */
export function warp(g, f) { g = g.clone(); const P = g.attributes.position, v = V(); for (let i = 0; i < P.count; i++) { v.fromBufferAttribute(P, i); f(v, i); P.setXYZ(i, v.x, v.y, v.z); } g.computeVertexNormals(); return g; }
/** Orientation that maps +Y onto direction d. */
export const upTo = d => new THREE.Quaternion().setFromUnitVectors(V(0, 1, 0), d.clone().normalize());
export const between = (a, b, sx = 1) => new THREE.Matrix4().compose(a.clone().lerp(b, .5), upTo(b.clone().sub(a)), V(sx, a.distanceTo(b), sx));
