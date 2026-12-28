// Everything of the map that does not come from the kit packs: other roads as plain far decks, plaza and bridges, ground, basins, walls, stairs, spiral columns, crossbeams. Taken from the grey shapes of src/map/solids.js and given the places the concrete materials read.
import * as THREE from 'three/webgpu';
class Grow { constructor(T, n) { this.a = new T(n); this.n = 0; } put(...v) { if (this.n + v.length > this.a.length) { const b = new this.a.constructor(this.a.length * 2 + v.length); b.set(this.a); this.a = b; } for (const x of v) this.a[this.n++] = x; } done() { return this.a.slice(0, this.n); } }
const KEEP = new Set(['road', 'deck', 'spiral', 'land', 'basin', 'wall', 'river', 'way']);       // all of it is 220,000 triangles: few large meshes cost less than leaving out what is out of view
// S: build(api, {}). lap: ids of the roads that come from the packs. zone(x, z): name of the set of materials
// rails: false leaves out the thin rails and posts (playing: they are shapes of the crowd, tools/world/rest.mjs)
export function restShapes(api, S, lap, zone = () => 'a', rails = true) {
  const cells = new Map(), piers = new Map(), span = new Map(), key = (x, z) => Math.round(x / 4) + ',' + Math.round(z / 4);
  for (const p of S.report.piers) if (lap.has(p.road) && p.road !== 'helix' || p.road === 'plaza') for (const dx of [-1, 0, 1]) for (const dz of [-1, 0, 1]) { const k = (Math.round(p.x / 4) + dx) + ',' + (Math.round(p.z / 4) + dz); let l = piers.get(k); if (!l) piers.set(k, l = []); l.push(p); }
  for (const b of Object.values(S.bags)) { const P = b.pos.a, O = b.own.a; for (let i = 0; i < b.own.n; i++) { let s = span.get(O[i]); if (!s) span.set(O[i], s = [1e9, -1e9]); for (const q of [1, 4, 7]) { const y = P[i * 9 + q]; if (y < s[0]) s[0] = y; if (y > s[1]) s[1] = y; } } } for (const [o, y] of S.bags.plain.tops || []) { const s = span.get(o); if (s && y > s[1]) s[1] = y; }
  for (const b of Object.values(S.bags)) {
    if (!b.count || b.name === 'skin' || b.name === 'glass' || b.name === 'plain' && !rails) continue; const d = b.done();
    for (let i = 0; i < d.own.length; i++) {
      const own = d.own[i], t = S.tags[own]; if (!KEEP.has(t.kind)) continue; const isLap = t.kind === 'road' && lap.has(t.id); if (isLap && t.part !== 'pillar') continue; const j = i * 9, p = d.position, n = d.normal, cx = (p[j] + p[j + 3] + p[j + 6]) / 3, cy = (p[j + 1] + p[j + 4] + p[j + 7]) / 3, cz = (p[j + 2] + p[j + 5] + p[j + 8]) / 3;
      if (t.part === 'pillar') { const l = piers.get(key(cx, cz)); if (l?.some(q => q.top - q.foot >= 2.4 && Math.hypot(cx - q.x, cz - q.z) < q.half * 1.5 && cy < q.top - .11)) continue; }
      const mat = b.name === 'asphalt' ? 'road' : b.name === 'paving' ? 'paving' : b.name === 'grass' || b.name === 'mud' ? b.name : b.name === 'plain' ? 'plain' : 'concrete', far = mat === 'grass' || mat === 'mud' || mat === 'plain', z0 = far ? 'a' : zone(cx, cz, cy), k = mat + '|' + z0 + (z0 === 'wet' ? cx > 54 : ''); let c = cells.get(k); if (!c) cells.set(k, c = { mat, zone: z0, P: new Grow(Float32Array, 4096), N: new Grow(Float32Array, 4096), U: new Grow(Float32Array, 2048), S: new Grow(Float32Array, 4096), A: new Grow(Float32Array, 4096), C: new Grow(Float32Array, 1024) });
      const [y0, y1] = span.get(own), seed = (own * .6180339) % 1, r = lap.has(t.id) ? 0 : 1;
      for (let q = 0; q < 9; q += 3) {
        const x = p[j + q], y = p[j + q + 1], z = p[j + q + 2], nx = n[j + q], ny = n[j + q + 1], nz = n[j + q + 2]; c.P.put(x, y, z); c.N.put(nx, ny, nz);
        if (mat === 'plain') { c.C.put(d.extra[i * 9 + q], d.extra[i * 9 + q + 1], d.extra[i * 9 + q + 2]); continue; } if (far) continue;
        if (mat === 'road') { const e = i * 12 + q / 3 * 4, m = d.extra[e + 3] % 100, code = m % 10; c.U.put(d.extra[e + 1], d.extra[e + 2]); c.S.put(d.extra[e], 0, 9, 0); c.A.put(0, code === 1 ? 3 : code === 2 ? 0 : 1, seed, r); }
        else if (mat === 'paving') { c.U.put(x, 999); c.S.put(z, 0, 9, 0); c.A.put(0, 0, seed, 1); }
        else if (Math.abs(ny) > .7) { c.U.put(x, y); c.S.put(z, 9, 9, 0); c.A.put(0, 0, seed, ny < 0 ? 2 : 0); }
        else { const h = Math.hypot(nx, nz) || 1; c.U.put((x * nz - z * nx) / h, y); c.S.put((x * nx + z * nz) / h % 8, Math.min(9, Math.max(0, y1 - y)), Math.min(9, Math.max(0, y - y0)), 0); c.A.put(0, 0, seed, t.part === 'pillar' || t.kind === 'spiral' || t.kind === 'basin' || t.kind === 'wall' ? 1 : 0); }
      }
    }
  }
  return [...cells.values()].map(c => ({ mat: c.mat, zone: c.zone, position: c.P.done(), normal: c.N.done(), uv: c.U.n ? c.U.done() : null, sp: c.S.n ? c.S.done() : null, iA: c.A.n ? c.A.done() : null, color: c.C.n ? c.C.done() : null }));
}
export function restMeshes(shapes, pick) {
  const out = []; for (const s of shapes) { const g = new THREE.BufferGeometry(), put = (n, a, k) => a && g.setAttribute(n, new THREE.BufferAttribute(a, k)); put('position', s.position, 3); put('normal', s.normal, 3); put('uv', s.uv, 2); put('sp', s.sp, 4); put('iA', s.iA, 4); put('color', s.color, 3); g.computeBoundingSphere(); g.computeBoundingBox(); const m = new THREE.Mesh(g, pick(s.mat, s.zone)); m.name = s.name || 'world ' + s.mat; m.frustumCulled = false; /* until every shader is made, index.js turns it on */ m.castShadow = true; m.receiveShadow = true; m.matrixAutoUpdate = false; m.userData.dry = s.zone !== 'wet'; out.push(m); } return out;
}
// 'wet' stands in the jade hall or the river and gets the water's light and wet edges, 'a' never pays for that
export const boxOf = (o, m) => { const x = o.map(p => p[0]), z = o.map(p => p[1]); return [Math.min(...x) - m, Math.min(...z) - m, Math.max(...x) + m, Math.max(...z) + m]; };
export const zoneOf = api => { const J = boxOf(api.map.basins.find(b => b.id === 'jade').outline, 30); return (x, z, y) => y < 12 && (x > J[0] && x < J[2] && z > J[1] && z < J[3] || x > 195 || z > 215) ? 'wet' : 'a'; };
export const sloped = P => { const n = P.length / 3, uv = new Float32Array(n * 2), sp = new Float32Array(n * 4), iA = new Float32Array(n * 4), N = new Float32Array(n * 3); for (let i = 0; i < n; i++) { uv[i * 2] = P[i * 3]; uv[i * 2 + 1] = 0; sp.set([P[i * 3 + 2], 9, 9, 0], i * 4); iA.set([0, 0, .4, 0], i * 4); N[i * 3 + 1] = 1; } return { mat: 'concrete', zone: 'wet', name: 'world slope', position: P, normal: N, uv, sp, iA }; };
// Playing: the undersides of the decks (blender/concrete/build.py, soffit) stop 3 cm before every joint and have no end faces, so from below the sky showed through as a bright line. A dark strip closes each joint: it follows the underside
// one centimetre inside the concrete and is laid into the shapes that are drawn anyway. The last line shades the corner of the plaza under the climb: the road above is a caster of the widest sun picture only, so the sun lit the tip of a beam there, a white triangle under the dark road. The film keeps its picture as it was
const HIGH = new Set(['pink', 'ring', 'helix', 'colonnade']);
export function closeJoints(shapes, api, lap, zone) {
  const add = { a: [], wet: [] }, plate = (at, q) => { const ny = (q[1][2] - q[0][2]) * (q[2][0] - q[0][0]) - (q[1][0] - q[0][0]) * (q[2][2] - q[0][2]), l = ny < 0 ? q : [q[3], q[2], q[1], q[0]], [a, b, c] = l, e = b.map((v, k) => v - a[k]), f = c.map((v, k) => v - a[k]), n = [e[1] * f[2] - e[2] * f[1], e[2] * f[0] - e[0] * f[2], e[0] * f[1] - e[1] * f[0]], m = Math.hypot(...n) || 1; add[zone(at[0], at[2], at[1])]?.push(...[0, 1, 2, 0, 2, 3].map(k => [l[k], n.map(v => v / m)])); };
  const point = (o, a, b, h) => [0, 1, 2].map(k => o.p[k] + o.r[k] * a + o.t[k] * b + o.u[k] * h);
  for (const r of api.roads) {
    if (!lap.has(r.id) || r.ground) continue; const n = Math.max(1, Math.round(r.length / (r.joints || 30)));
    for (let i = 0; i <= n; i++) {                              // 0 and n: where two roads meet
      const o = r.line.at(r.length * i / n), W = o.w, box = HIGH.has(r.id) && W > 9.2, x1 = W * (box ? .235 : .33), x2 = W * (box ? .205 : .3) - .03, H = box ? 1.8 : .95, z1 = box ? -.7 : -.52, half = [[W / 2 - .2, -.335], [x1 + .02, z1 + .01], [x2, .012 - H]], prof = [...half, ...half.map(([a, h]) => [-a, h]).reverse()];
      for (let k = 1; k < prof.length; k++) { const [a, h] = prof[k - 1], [b, g] = prof[k]; plate(o.p, [point(o, a, -.07, h), point(o, b, -.07, g), point(o, b, .07, g), point(o, a, .07, h)]); }
    }
  }
  const c = api.roads.find(r => r.id === 'climb'); if (c && lap.has('climb')) for (let s = 248; s < 262; s++) { const o = c.line.at(s), q = c.line.at(s + 1); for (const [a, h, b, g] of [[3.17, -.5, 4.5, -.33], [4.5, -.33, 6, -.33]]) plate(o.p, [point(o, a, 0, h), point(o, b, 0, g), point(q, b, 0, g), point(q, a, 0, h)]); }
  for (const z in add) { const l = add[z], s = shapes.find(s => s.mat === 'concrete' && s.zone === z), n = l.length; if (!n || !s) continue; const more = { position: v => v[0], normal: v => v[1], uv: v => [v[0][0], v[0][1]], sp: v => [v[0][2], 9, 9, 0], iA: () => [0, 0, .3, 2] }; for (const k in more) { const b = more[k](l[0]).length, a = new Float32Array(s[k].length + n * b); a.set(s[k]); l.forEach((v, i) => a.set(more[k](v), s[k].length + i * b)); s[k] = a; } }
  return shapes;
}
