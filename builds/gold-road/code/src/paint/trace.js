// Rays through triangles in WGSL, and the shapes they need. Two floors: a short list of placed pieces (cells of the world, car body, doors, wheels), each with its own tree.
// The trees are built by three-mesh-bvh on the processor and repacked: one node holds the boxes of both children, so a step costs one read.
import { BufferGeometry, BufferAttribute } from 'three'; import { MeshBVH, SAH, CENTER } from 'three-mesh-bvh';
export const KIND = { matte: 0, road: 1, metal: 2, petal: 3, leaf: 4, facade: 5, paint: 8, dark: 9, glass: 10, red: 11, white: 12, rubber: 13, chrome: 14 };
const FILM = typeof location === 'undefined' || new URLSearchParams(location.search).has('film');       // playing: a tree made three times as fast, the rays take a little longer
export const NODE = 16, TRI = 12, PLACE = 20;                 // numbers per node, triangle, placed piece
const sq = v => Math.max(0, Math.min(255, Math.round(Math.sqrt(Math.max(0, v)) * 255)));
export const packColour = (r, g, b, a = 0) => (sq(r) | sq(g) << 8 | sq(b) << 16 | (a & 255) << 24) >>> 0;             // square root steps, so dark tones keep detail
// One piece -> { nodes, tris, lo, hi, count }. positions: 9 numbers per triangle or with index. colour and fill: 3 numbers per corner (linear, fill = light it sends out by itself / 8), kind: one number or one per triangle
export function pack({ positions, index = null, colour = null, fill = null, kind = 0, leaf = 4 }) {
  const n = (index ? index.length : positions.length / 3) / 3, g = new BufferGeometry(), at = new Uint32Array(n * 3); for (let i = 0; i < n * 3; i++) at[i] = index ? index[i] : i; g.setAttribute('position', new BufferAttribute(positions, 3)); g.setIndex(new BufferAttribute(at.slice(), 1));
  const bvh = new MeshBVH(g, { indirect: true, strategy: FILM ? SAH : CENTER, targetLeafSize: leaf, maxDepth: 30 }), order = bvh._indirectBuffer, root = bvh._roots[0], F = new Float32Array(root), U = new Uint32Array(root), S = new Uint16Array(root), tris = new ArrayBuffer(n * TRI * 4), tf = new Float32Array(tris), tu = new Uint32Array(tris);
  for (let k = 0; k < n; k++) {
    const t = order[k], o = k * TRI, a = at[t * 3] * 3, b = at[t * 3 + 1] * 3, c = at[t * 3 + 2] * 3, P = positions; for (let i = 0; i < 3; i++) { tf[o + i] = P[a + i]; tf[o + 4 + i] = P[b + i] - P[a + i]; tf[o + 8 + i] = P[c + i] - P[a + i]; }
    const m = (A, i) => (A[a + i] + A[b + i] + A[c + i]) / 3, kd = typeof kind === 'number' ? kind : kind[t]; tu[o + 3] = colour ? packColour(m(colour, 0), m(colour, 1), m(colour, 2), kd) : packColour(.3, .3, .3, kd); tu[o + 7] = fill ? packColour(m(fill, 0), m(fill, 1), m(fill, 2), 255) : 0; tu[o + 11] = t;
  }
  const list = [], isLeaf = i => S[i * 16 + 15] === 0xffff, right = i => i + U[i * 8 + 6];                    // inner nodes get new numbers in the order we meet them
  const num = new Map(); const walk = [0]; if (!isLeaf(0)) num.set(0, 0); while (walk.length) { const i = walk.pop(); if (isLeaf(i)) continue; num.set(i, list.length); list.push(i); walk.push(right(i), i + 1); }
  const nodes = new ArrayBuffer(Math.max(1, list.length) * NODE * 4), nf = new Float32Array(nodes), nu = new Uint32Array(nodes);
  const child = (o, i) => { if (i < 0) { nf.fill(1e9, o, o + 3); nf.fill(-1e9, o + 4, o + 7); nu[o + 3] = 0; nu[o + 7] = 0; return; } for (let k = 0; k < 3; k++) { nf[o + k] = F[i * 8 + k]; nf[o + 4 + k] = F[i * 8 + 3 + k]; } if (isLeaf(i)) { nu[o + 3] = U[i * 8 + 6]; nu[o + 7] = S[i * 16 + 14]; } else { nu[o + 3] = num.get(i); nu[o + 7] = 0; } };
  if (!list.length) { child(0, 0); child(8, -1); } else list.forEach((i, k) => { child(k * NODE, i + 1); child(k * NODE + 8, right(i)); });
  return { nodes: nu, tris: tu, lo: [F[0], F[1], F[2]], hi: [F[3], F[4], F[5]], count: n, order };
}
// Everything a shader needs. Bindings 0 to 2 of its group 0.
export const TRACE = /* wgsl */`
struct Node { a: vec3f, l: u32, b: vec3f, nl: u32, c: vec3f, r: u32, d: vec3f, nr: u32 };
struct Tri { v: vec3f, c: u32, e: vec3f, f: u32, g: vec3f, id: u32 };
struct Place { x: vec4f, y: vec4f, z: vec4f, lo: vec3f, root: u32, hi: vec3f, own: u32 };       // rows of world to piece. own: 1 = part of the car
@group(0) @binding(0) var<storage, read> nodes: array<Node>;
@group(0) @binding(1) var<storage, read> tris: array<Tri>;
@group(0) @binding(2) var<storage, read> places: array<Place>;
struct Hit { t: f32, tri: u32, place: u32, back: bool };
var<private> H: Hit; var<private> O: vec3f; var<private> D: vec3f; var<private> N0: vec3f; var<private> OWN: bool; var<private> P0: u32; var<private> stack: array<u32, 32>;
fn leaf(first: u32, n: u32) {
  for (var i = first; i < first + n; i++) {
    let T = tris[i]; let p = cross(D, T.g); let det = dot(T.e, p); if (abs(det) < 1e-14) { continue; } let k = 1. / det; let s = O - T.v; let u = dot(s, p) * k; if (u < 0. || u > 1.) { continue; }
    let q = cross(s, T.e); let v = dot(D, q) * k; if (v < 0. || u + v > 1.) { continue; } let t = dot(T.g, q) * k; if (t <= 1e-4 || t >= H.t) { continue; }
    if (OWN && t < .06 && (det < 0. || dot(normalize(cross(T.e, T.g)), N0) > .3)) { continue; }                // the very same panel, seen from its own flat triangle
    H.t = t; H.tri = i; H.place = P0; H.back = det < 0.;
  }
}
fn walk(root: u32, base: u32) {
  let inv = 1. / select(D, vec3f(1e-9), abs(D) < vec3f(1e-9)); var top = 0; var at = root;
  for (var step = 0; step < 400; step++) {
    let n = nodes[at]; let a0 = (n.a - O) * inv; let a1 = (n.b - O) * inv; let b0 = (n.c - O) * inv; let b1 = (n.d - O) * inv;
    let an = min(a0, a1); let af = max(a0, a1); let bn = min(b0, b1); let bf = max(b0, b1);
    let ta = max(max(an.x, an.y), max(an.z, 0.)); let tb = max(max(bn.x, bn.y), max(bn.z, 0.));
    var L = ta <= min(min(af.x, af.y), min(af.z, H.t)); var R = tb <= min(min(bf.x, bf.y), min(bf.z, H.t));
    if (L && n.nl > 0u) { leaf(base + n.l, n.nl); L = false; } if (R && n.nr > 0u) { if (tb < H.t) { leaf(base + n.r, n.nr); } R = false; }
    if (L && R) { let near = ta <= tb; stack[top] = select(n.l, n.r, near) + root; top++; at = select(n.r, n.l, near) + root; }
    else if (L) { at = n.l + root; } else if (R) { at = n.r + root; } else { if (top == 0) { return; } top--; at = stack[top]; }
  }
}
// Nearest hit. n0: direction of the surface the ray leaves, what: 1 only the world, 2 only the car, 3 both
fn trace(o: vec3f, d: vec3f, far: f32, n0: vec3f, what: u32, count: u32) -> bool {
  H = Hit(far, 0u, 0u, false);
  for (var i = 0u; i < count; i++) {
    let p = places[i]; OWN = (p.own & 0xffu) == 1u; if ((what & select(1u, 2u, OWN)) == 0u) { continue; }
    O = vec3f(dot(p.x, vec4f(o, 1.)), dot(p.y, vec4f(o, 1.)), dot(p.z, vec4f(o, 1.))); D = vec3f(dot(p.x.xyz, d), dot(p.y.xyz, d), dot(p.z.xyz, d));
    let inv = 1. / select(D, vec3f(1e-9), abs(D) < vec3f(1e-9)); let a = (p.lo - O) * inv; let b = (p.hi - O) * inv; let mn = min(a, b); let mx = min(max(a, b), vec3f(H.t)); if (max(max(mn.x, mn.y), max(mn.z, 0.)) > min(mx.x, min(mx.y, mx.z))) { continue; }
    if (OWN) { N0 = vec3f(dot(p.x.xyz, n0), dot(p.y.xyz, n0), dot(p.z.xyz, n0)); } P0 = i; walk(p.root, p.own >> 8u);
  }
  return H.t < far;
}
fn unpackC(c: u32) -> vec3f { let v = vec3f(f32(c & 255u), f32((c >> 8u) & 255u), f32((c >> 16u) & 255u)) / 255.; return v * v; }
fn hitNormal() -> vec3f { let T = tris[H.tri]; let p = places[H.place]; let n = normalize(cross(T.e, T.g)); let w = n.x * p.x.xyz + n.y * p.y.xyz + n.z * p.z.xyz; return select(w, -w, H.back); }
`;
