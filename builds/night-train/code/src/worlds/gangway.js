// The short bellows passage between two carriages. Each world owns half of it; the doorway to the next world is its middle.
import * as THREE from 'three';
import { pmat } from '../core/mats.js';
import { portalMat } from '../core/engine.js';
import { Builder, V, mtx, box, rbox, cyl, sph, torus, tube, para, extrude, shape, archPts, lerp, TAU, mulberry } from '../core/geo.js';
import { brass, glowMat, glows } from '../core/lib.js';
import { LEN, MID } from '../path.js';
export const AP = { w: .96, h: 2.1 }; // clear arched opening every end wall must have, floor at y=0
/** opts: front / rear halves to build, accent: colour of this carriage's light on its own front end wall, wall: false when the world draws its own end wall. */
export function gangway(scene, { front = true, rear = true, fallback = [0, 0, 0] } = {}) {
  const g = new THREE.Group(); scene.add(g); const B = new Builder(), S = new Builder(); const HW = .62, H = 2.32;
  const hide = pmat({ name: 'bellows', color: 0x1b1d24, rough: .7, double: true, H: `return .0012*fbm(p*60.);`, S: `float n=fbm(vWp*6.); col*=.6+.9*n; float fr=smoothstep(.52,.78,fbm(vWp*vec3(9.,5.,9.))+.18*smoothstep(1.2,0.,vWp.y)); col=mix(col,vec3(.42,.50,.62),fr*.55); rgh=mix(.62,.8,fr);` });
  const steel = pmat({ name: 'tread', color: 0x4a4f58, metal: .8, rough: .45, hf: 30, H: `vec2 q=p.xz*22.; vec2 f=fract(q)-.5; float c=mod(floor(q.x)+floor(q.y),2.); vec2 e=c>.5?vec2(f.x+f.y,f.x-f.y):vec2(f.x-f.y,f.x+f.y); return .0016*smoothstep(.5,.3,length(e*vec2(.55,2.4)));`, S: `float n=fbm(P*8.); col*=.6+.7*n; float sn=smoothstep(.5,.72,fbm(vWp*5.)+.35*smoothstep(.25,.55,abs(vWp.x))); col=mix(col,vec3(.66,.75,.9),sn); mtl*=1.-sn; rgh=mix(rgh,.8,sn);` });
  const paint = pmat({ name: 'endwall', color: 0x0b1024, rough: .3, clearcoat: 1, ccRough: .08, S: `col*=.7+.6*fbm(vWp*3.); float fr=smoothstep(.6,.85,fbm(vWp*7.)); col=mix(col,vec3(.34,.40,.50),fr*.35);` }), br = brass();
  const half = (z0, d) => { // z0: end wall, d: +1 gangway extends toward +z
    const N = 5; for (let k = 0; k < N; k++) { const a = z0 + d * MID * k / N, b = z0 + d * MID * (k + 1) / N, m = (a + b) / 2; const sec = r => [[-HW - r, 0], [-HW - r, H - .22], [-HW + .16 - r * .6, H + r], [HW - .16 + r * .6, H + r], [HW + r, H - .22], [HW + r, 0]];
      const strip = (za, ra, zb, rb) => { const A = sec(ra), C = sec(rb); return para((u, v) => { const q = u * (A.length - 1), i = Math.min(A.length - 2, Math.floor(q)), f = q - i; const P = v ? C : A; return [lerp(P[i][0], P[i + 1][0], f), lerp(P[i][1], P[i + 1][1], f), v ? zb : za]; }, 40, 1); }; B.add(hide, strip(a, 0, m, .07)); B.add(hide, strip(m, .07, b, 0)); }
    B.add(steel, box(HW * 2 + .1, .03, MID), mtx([0, -.015, z0 + d * MID / 2])); B.add(paint, extrude(shape([[-HW - .2, 0], [HW + .2, 0], [HW + .2, H + .2], [-HW - .2, H + .2]], [archPts(AP.w, AP.h, AP.w / 2, 30, 0, .002)]), .02), mtx([0, 0, d > 0 ? z0 : z0 - .02]));
    B.add(br, tube(archPts(AP.w + .03, AP.h + .015, AP.w / 2 + .015, 30).slice(1).concat([[-AP.w / 2 - .015, 0]]).map(p => [p[0], p[1], 0]), .016, 140, 8), mtx([0, 0, z0 + d * .024]));
    for (const s of [-1, 1]) { B.add(br, tube([[s * .56, .82, z0 + d * .05], [s * .53, .95, z0 + d * .09], [s * .53, 1.25, z0 + d * .09], [s * .56, 1.38, z0 + d * .05]], .012, 24, 8)); } S.add(glowMat(0x9cc4ff, 3), sph(.035, 16, 12), mtx([0, H - .06, z0 + d * .3], [0, 0, 0], [1, .5, 1])); B.add(br, torus(.045, .008, 24, 8), mtx([0, H - .04, z0 + d * .3], [Math.PI / 2, 0, 0]));
    const l = new THREE.PointLight(0xa8c8ff, 1.5, 3.5, 2); l.position.set(0, H - .2, z0 + d * .32); l.layers.enableAll(); scene.add(l);
    const rnd = mulberry(5 + z0); scene.add(glows([...Array(90)].map(() => ({ p: [(rnd() - .5) * 1.1, rnd() * 2.2, z0 + d * rnd() * MID], c: 0xcfe2ff, s: .012 + .012 * rnd(), k: .35, seed: rnd() })), { soft: .02, move: `float a=fract(vC.w*7.+uT*(.5+vC.w)); c.x+=(a-.5)*.7*(vC.w>.5?1.:-1.); c.y=mod(c.y-uT*(.5+.6*vC.w)+sin(uT*3.+vC.w*40.)*.05,2.2);` })); };
  if (front) half(0, 1); if (rear) half(-LEN, -1); B.build(g); S.build(g, { cast: false });
  let portal = null; if (rear) { const b = new Builder(); b.add(portalMat(fallback), new THREE.PlaneGeometry(HW * 2 + .3, H + .3), mtx([0, H / 2, -LEN - MID])); const pg = new THREE.Group(); b.build(pg, { cast: false }); scene.add(pg); portal = pg.children[0]; }
  return { group: g, portal };
}
