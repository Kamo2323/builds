// THE LAND: height of the ground beside the road, sampled from the finished rock (tools/rock/make.py maps -> land_map.js, every half metre) for the start hill, the ridge (s 0..186) and the landing pillar (s 240..286).
// landY(x,z) -> world y of the highest surface there. landAt(x,z) -> {s,t,y,w}: place along the road, metres to the right of it, ground height, half width of the road. Outside of the maps a rough formula answers (or -90 beside the cliffs).
// flat(x,z,r=.5) -> 0..1 how level the ground is within r metres (1 = a tree can stand there).
import * as K from './track.js'
import {MAPS} from './land_map.js'
for (const k in MAPS) { const m = MAPS[k], b = atob(m.h), u = new Uint8Array(b.length); for (let i = 0;i < u.length;i++) u[i] = b.charCodeAt(i); m.a = new Int16Array(u.buffer) }
const look = (m,x,z) => { const u = (x-m.x)/m.st, v = (z-m.z)/m.st, i = Math.floor(u), j = Math.floor(v); if (i < 0 || j < 0 || i >= m.nx-1 || j >= m.nz-1) return null; const a = u-i, b = v-j, q = j*m.nx+i, h = m.a; return ((h[q]*(1-a)+h[q+1]*a)*(1-b)+(h[q+m.nx]*(1-a)+h[q+m.nx+1]*a)*b)*.01 }
export const mapY = (x,z) => look(MAPS.land, x, z) ?? look(MAPS.main, x, z)
const END = K.zone('kick1').b, A = K.arrays
const near = (x,z) => { let b = 1e9, i0 = 0; const n = Math.floor(END/K.DS); for (let i = 0;i < n;i += 8) { const d = (A.x[i]-x)**2+(A.z[i]-z)**2; if (d < b) { b = d; i0 = i } } for (let i = Math.max(0, i0-8);i <= Math.min(n, i0+8);i++) { const d = (A.x[i]-x)**2+(A.z[i]-z)**2; if (d < b) { b = d; i0 = i } } return i0*K.DS }
const h2 = (x,y) => { const s = Math.sin(x*127.1+y*311.7)*43758.5453; return s-Math.floor(s) }
export const noise = (x,y) => { const i = Math.floor(x), j = Math.floor(y), f = x-i, g = y-j, u = f*f*(3-2*f), v = g*g*(3-2*g); return K.mix(K.mix(h2(i, j), h2(i+1, j), u), K.mix(h2(i, j+1), h2(i+1, j+1), u), v) }
export function landAt(x,z) {
  const M = look(MAPS.main, x, z); if (M !== null) { const q = K.locate(x, M, z, 263, 24); return {s:q.s, t:q.t, w:K.at(q.s).w, y:M} }
  const s = near(x, z), o = K.at(s), t = (x-o.x)*Math.cos(o.h)+(z-o.z)*Math.sin(o.h), a = Math.abs(t), d = Math.max(0, a-o.w-.35), rid = K.sm(55, 95, s)          // rid: 0 = wooded hill of the start, 1 = knife edge
  const bump = (noise(x*.35, z*.35)-.5)*.9+(noise(x*.9+7, z*.9)-.5)*.35, hill = -.10*d-.012*d*d+(t > 0 ? .55*K.sm(0, 3, d) : .15*K.sm(0, 3, d)), edge = -.12*d-.55*Math.max(0, d-1.6)**1.55
  const L = look(MAPS.land, x, z); if (L !== null) return {s, t, w:o.w, y:L}
  return {s, t, w:o.w, y:o.y+t*0+K.mix(hill, edge, rid)+bump*K.sm(0, 2.2, d)-.04}
}
export const landY = (x,z) => landAt(x, z).y
export const flat = (x,z,r=.5) => { const y = landY(x, z), d = Math.max(...[[r,0],[-r,0],[0,r],[0,-r]].map(([a,b]) => Math.abs(landY(x+a, z+b)-y))); return 1-K.sm(.35*r, 1.1*r, d) }
