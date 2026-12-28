// The solid shape of the plant part's test road (src/plants/stage.js): what wheels, boots and the camera feel, what the car's paint mirrors, and a plain road to look at when the real one fails.
// d: metres to the right of the middle, h: height. All numbers are read from stage.js, which keeps them inside its code.
export const FROM = -28, TO = 186, LEFT = -5.3, RIGHT = 5.05, HEDGE = 4.5, STEP = 2;                       // HEDGE: the flowers on the right hang this far in, car and camera stay out of them
// a straight, then a bend to the right: the same sums as road() in stage.js, for when that file is gone
export function line({ straight = 26, R = 150 } = {}) { const at = s => { if (s < straight) return { p: [s, 0, 0], t: [1, 0, 0], r: [0, 0, 1] }; const a = (s - straight) / R; return { p: [straight + Math.sin(a) * R, 0, R - Math.cos(a) * R], t: [Math.cos(a), 0, Math.sin(a)], r: [-Math.sin(a), 0, Math.cos(a)] }; }; return { at, side: (k, d) => ({ at: s => { const f = at(s); return { p: [f.p[0] + f.r[0] * d * k, 0, f.p[2] + f.r[2] * d * k], t: f.t, n: [-f.r[0] * k, 0, -f.r[2] * k] }; } }) }; }
class Bag {
  constructor(path) { this.path = path; this.p = []; this.c = []; this.k = []; }
  point(s, d, h) { const f = this.path.at(s); return [f.p[0] + f.r[0] * d, f.p[1] + h, f.p[2] + f.r[2] * d]; }
  quad(A, B, C, D, colour, kind) { this.p.push(...A, ...B, ...C, ...A, ...C, ...D); for (let i = 0; i < 6; i++) this.c.push(...colour); this.k.push(kind, kind); }
  // a strip along the road from (d0, h0) to (d1, h1). Rising h: it looks to the right. Falling d: it looks up
  strip(d0, h0, d1, h1, colour, kind = 0, a = FROM - 2, b = TO + 4) { for (let s = a; s < b - .01; s += STEP) { const e = Math.min(b, s + STEP); this.quad(this.point(s, d0, h0), this.point(e, d0, h0), this.point(e, d1, h1), this.point(s, d1, h1), colour, kind); } }
  box(d0, d1, h0, h1, colour, kind, a, b) { this.strip(d1, h0, d1, h1, colour, kind, a, b); this.strip(d0, h1, d0, h0, colour, kind, a, b); this.strip(d1, h1, d0, h1, colour, kind, a, b); }
  // across the road, both faces
  across(s, h0, h1, colour, kind, d0 = LEFT - .25, d1 = RIGHT + .25) { const a = this.point(s, d0, h0), b = this.point(s, d1, h0), c = this.point(s, d1, h1), d = this.point(s, d0, h1); this.quad(a, b, c, d, colour, kind); this.quad(b, a, d, c, colour, kind); }
  // the end of the road: one face that looks along the road (way 1) or back (way -1)
  face(s, way, h0 = -.3, h1 = 7) { const a = this.point(s, LEFT - .25, h0), b = this.point(s, RIGHT + .25, h0), c = this.point(s, RIGHT + .25, h1), d = this.point(s, LEFT - .25, h1); way > 0 ? this.quad(b, a, d, c, PALE, 0) : this.quad(a, b, c, d, PALE, 0); }
  data() { return { positions: new Float32Array(this.p), colour: new Float32Array(this.c), kind: new Uint8Array(this.k) }; }
}
const ROAD = [.12, .12, .12], PALE = [.30, .29, .265], GREY = [.2, .195, .18], PINK = [.62, .035, .20], GREEN = [.03, .05, .015], MARK = [.55, .54, .5];
export function solids(path) {
  const road = new Bag(path), wall = new Bag(path), low = new Bag(path), show = new Bag(path);
  road.strip(RIGHT + .23, 0, LEFT - .25, 0, ROAD, 1);
  wall.box(-6.8, -6.6, -1, 4.6, GREY, 0);                                                                                                       // the old wall behind the flowers, the only thing here the camera may bump into
  // Only the faces that look at the road, up to 7 m. A second face behind them catches a car that comes in fast and pushes it outwards. The camera looks past them.
  low.strip(LEFT, -.3, LEFT, 7, PALE); low.strip(HEDGE, 7, HEDGE, -.3, PALE); low.face(FROM, 1); low.face(TO, -1);
  show.strip(RIGHT, 0, LEFT, 0, ROAD, 1); show.strip(-4.5, .004, -4.6, .004, MARK, 1); show.strip(4.6, .004, 4.5, .004, MARK, 1); show.box(LEFT - .25, LEFT, -.3, .82, PALE, 0); show.box(RIGHT, RIGHT + .23, -.3, .8, PALE, 0); show.box(-6.8, -6.6, -1, 4.6, GREY, 0);
  return { road, wall, low, show, colours: { PINK, GREEN } };
}
// what the paint sees: road, walls and the flowers as plain pink and green slabs
export function mirrored(path, KIND, from, to) { const { show, colours: { PINK, GREEN } } = solids(path), P = KIND?.petal ?? 3, L = KIND?.leaf ?? 4; for (let s = from; s < to; s += 2) { const n = Math.abs(Math.sin(s * 12.9)) , top = 3.9 + n * .9; show.box(-6.6, -6.0 + n * .3, 1.0, top, n > .72 ? GREEN : PINK, n > .72 ? L : P, s, s + 2); show.box(5.15, 5.45, .55 + n * .2, 1.0 + n * .25, n > .5 ? GREEN : PINK, n > .5 ? L : P, s, s + 2); } return show.data(); }
export function pieces(path) { const S = solids(path), P = (b, surface, thin) => ({ positions: b.data().positions, index: null, surface, thin }); return [P(S.road, 'road', false), P(S.wall, 'concrete', false), P(S.low, 'concrete', true)]; }
export function plainRoad(THREE, path) { const d = solids(path).show.data(), g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(d.positions, 3)); g.setAttribute('color', new THREE.BufferAttribute(d.colour, 3)); g.computeVertexNormals(); const m = new THREE.Mesh(g, new THREE.MeshStandardNodeMaterial({ vertexColors: true, roughness: .9 })); m.castShadow = m.receiveShadow = true; m.name = 'plain road'; return m; }
export function endBlocks(THREE, path) { const b = new Bag(path); for (const s of [FROM, TO]) { b.across(s, 0, .9, PALE, 0); b.across(s + (s < 0 ? -.4 : .4), 0, .9, PALE, 0); const k = s < 0 ? -.4 : 0; b.strip(RIGHT, .9, LEFT, .9, PALE, 0, s + k, s + k + .4); } const d = b.data(), g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(d.positions, 3)); g.computeVertexNormals(); const m = new THREE.Mesh(g, new THREE.MeshStandardNodeMaterial({ color: '#97928a', roughness: .92 })); m.castShadow = m.receiveShadow = true; m.name = 'end blocks'; return m; }
