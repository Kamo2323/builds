// THE ROAD. Old irregular granite slabs, each one a real body with its own outline, tilt and height, laid along K.at(s,t). Bed of earth and moss in the joints, rough edge stones, masonry under the two take-offs.
// Others use: roadU(s,t) = height in metres of the stone surface above K.at(s,t,0) (negative in the joints), slabParts(ctx) = loose slabs and blocks with their material.
// Everything is made at load from seeded random numbers, so it is the same on every run.
import * as T from 'three'
import * as K from './track.js'
import {mat} from './core.js'
import {REAL} from './look.js'
import {KIT,SLAB,BED,BLOCK} from './road_real.js'
import {landY} from './land.js'
export const STRETCH = [[0, K.zone('kick1').b], [K.zone('pillarA').a, K.zone('kick2').b]]          // where there is paving
export const MORE = [{s:181.2, hw:3.4, hgt:5.6, r:.36, roof:1}, {s:280.9, hw:3.4, hgt:5.6, r:.36, roof:1}]   // two more big gates, right before the take-offs: he jumps through them. They belong to gates.js and are not in GATES of track.js
{ const g = K.GATES.find(g => Math.abs(g.s-90.5) < .1); if (g) g.s = 84; for (const g of K.GATES) if (g.roof && g.s > 70) g.hw = 3.4 }                                 // the second big gate: where track.js has it (90.5) the lens of the film (4.67 s) brushes its left post. Here it stands while the lens is still over the slabs
export const OUTER = s => K.at(s).w+.42                                                              // how far the slabs reach to the sides
// ---- numbers and noise
export const rng = a => () => { a |= 0; a = a+0x6D2B79F5|0; let t = Math.imul(a^a>>>15, 1|a); t = t+Math.imul(t^t>>>7, 61|t)^t; return ((t^t>>>14)>>>0)/4294967296 }
const PM = new Uint8Array(512), GX = new Float32Array(256), GY = new Float32Array(256), GZ = new Float32Array(256)
{ const r = rng(77), p = [...Array(256).keys()]; for (let i = 255;i > 0;i--) { const j = r()*(i+1)|0; [p[i], p[j]] = [p[j], p[i]] } for (let i = 0;i < 512;i++) PM[i] = p[i&255]; for (let i = 0;i < 256;i++) { const z = r()*2-1, a = r()*6.2831853, q = Math.sqrt(1-z*z); GX[i] = q*Math.cos(a)*1.5; GY[i] = q*Math.sin(a)*1.5; GZ[i] = z*1.5 } }
const fd = t => t*t*t*(t*(t*6-15)+10)
export function pn(x,y,z=.37) {   // gradient noise, about -1..1
  const i = Math.floor(x), j = Math.floor(y), k = Math.floor(z), a = x-i, b = y-j, c = z-k, u = fd(a), v = fd(b), w = fd(c), X = i&255, Y = j&255, Z = k&255
  const A = PM[X]+Y, B = PM[X+1&255]+Y, h = (q,x,y,z) => GX[q]*x+GY[q]*y+GZ[q]*z
  const g = (o,dx,dy,dz) => h(PM[PM[o&255]+(Z+(dz?1:0))&255], a-dx, b-dy, c-dz)
  const l = (p,q,t) => p+(q-p)*t
  return l(l(l(g(A,0,0,0), g(B,1,0,0), u), l(g(A+1,0,1,0), g(B+1,1,1,0), u), v), l(l(g(A,0,0,1), g(B,1,0,1), u), l(g(A+1,0,1,1), g(B+1,1,1,1), u), v), w)
}
const cl = K.clamp, mix = K.mix, sm = K.sm
// ---- fast K.at for many points
class Line {
  constructor(a,b) { this.a = a; this.b = b; const n = this.n = Math.round((b-a)/K.DS); this.f = new Float64Array((n+1)*9); this.w = new Float32Array(n+1); for (let i = 0;i <= n;i++) { const o = K.at(Math.min(a+i*K.DS, b-1e-4)); this.f.set([o.x,o.y,o.z,...o.r,...o.n], i*9); this.w[i] = o.w } }
  W(s) { const q = cl((s-this.a)/K.DS, 0, this.n-1e-6), i = q|0; return mix(this.w[i], this.w[i+1], q-i) }
  put(s,t,u,o,j) { const q = (s-this.a)/K.DS, i = cl(Math.floor(q), 0, this.n-1), k = q-i, f = this.f, e = i*9; for (let c = 0;c < 3;c++) { const g = d => f[e+d+c]+(f[e+9+d+c]-f[e+d+c])*k; o[j+c] = g(0)+g(3)*t+g(6)*u } }
}
const lines = STRETCH.map(([a,b]) => new Line(a, b)), lineAt = s => s < lines[1].a-1 ? lines[0] : lines[1]
// ---- where the slabs lie: always fill the lowest place of the skyline, so joints never run through
const HW = 3
function layout(a,b,R) {
  let sky = [{p:-HW, q:HW, s:a}]; const out = []
  if (a > 100) { sky = []; let p = -HW; while (p < HW) { let q = p+.6+R()*.6; if (HW-q < .6) q = HW; sky.push({p, q, s:a+.15+[.75,.2,1.05,.5,.05,.65,.3,.9,.4,1.0][sky.length%10]*(.8+.4*R())}); p = q } }          // on the pillar the paving begins ragged, the first stones are gone
  for (let guard = 0;guard < 9000;guard++) {
    let i = 0; for (let k = 1;k < sky.length;k++) if (sky[k].s < sky[i].s) i = k
    const g = sky[i]; if (g.s >= b-.45) break
    const w = g.q-g.p, z = mix(mix(1.34, 1.0, sm(13, 18, g.s)), .92+.30*sm(-.1, .45, pn(g.s*.21, g.p*.5, 8.8)), sm(50, 95, g.s)); let p = g.p, q = g.q      // z: smaller stones on the ridge
    if (w > 1.7*z || w > 1.15*z && R() < .45) { let d = (.62+R()*.95)*z; if (w-d < .55*z) d = w*(.4+.2*R()); if (R() < .5) q = p+d; else p = q-d }
    const wide = q-p; let s1 = g.s+(guard < 6 ? .3+R()*.8 : cl(.46+.62*R()*R()+(wide < .7 ? .2*R() : 0), .4, 1.15)*z)
    for (const n of [sky[i-1], sky[i+1]]) if (n && Math.abs(n.s-s1) < .15*z && n.s > g.s+.36*z) s1 = n.s
    if (b-s1 < .36) s1 = b-(Math.abs((p+q)/2) > 1.0 ? [.02,.30,.10,.42,.0,.22][out.length%6] : .03)
    out.push({c:[[p,g.s],[q,g.s],[q,s1],[p,s1]], k:[0,q >= HW-1e-6 ? 2 : 0,0,p <= -HW+1e-6 ? 2 : 0]})          // k: kind of each side 0 joint, 1 crack, 2 open side
    const add = []; if (p > g.p+1e-6) add.push({p:g.p, q:p, s:g.s}); add.push({p, q, s:s1}); if (q < g.q-1e-6) add.push({p:q, q:g.q, s:g.s}); sky.splice(i, 1, ...add)
    for (let k = sky.length-1;k > 0;k--) if (Math.abs(sky[k].s-sky[k-1].s) < 1e-6) { sky[k-1].q = sky[k].q; sky.splice(k, 1) }
  }
  // old damage: some slabs are cracked in two, some lost a corner
  const res = [], R2 = rng(a+811)
  for (const o of out) {
    const [A,B,C,D] = o.c, w = B[0]-A[0], h = C[1]-B[1], x = R()
    if (x < .13 && Math.max(w, h) > .85) {
      const f = .3+.4*R(), g = cl(f+(R()-.5)*.5, .2, .8)
      if (w > h) { const e = [mix(A[0], B[0], f), A[1]], l = [mix(D[0], C[0], g), C[1]]; res.push({c:[A,e,l,D], k:[o.k[0],1,o.k[2],o.k[3]]}, {c:[e,B,C,l], k:[o.k[0],o.k[1],o.k[2],1]}) }
      else { const e = [B[0], mix(B[1], C[1], f)], l = [A[0], mix(A[1], D[1], g)]; res.push({c:[A,B,e,l], k:[o.k[0],o.k[1],1,o.k[3]]}, {c:[l,e,C,D], k:[1,o.k[1],o.k[2],o.k[3]]}) }
    } else if ((x < .24 || x < .44 && A[1] > 60) && w > .6 && h > .5) {
      const Q = x < .24 ? R : R2, far = x < .24 ? .2 : .30, e = .14+far*Q(), f = .14+far*Q(), keep = Q() < .7
      if (Q() < .5) { res.push({c:[A,B,[C[0],C[1]-f],[C[0]-e,C[1]],D], k:[o.k[0],o.k[1],1,o.k[2],o.k[3]]}); if (keep) res.push({c:[[C[0],C[1]-f],C,[C[0]-e,C[1]]], k:[o.k[1],o.k[2],1], small:1}) }
      else { res.push({c:[[A[0]+e,A[1]],B,C,D,[A[0],A[1]+f]], k:[o.k[0],o.k[1],o.k[2],o.k[3],1]}); if (keep) res.push({c:[A,[A[0]+e,A[1]],[A[0],A[1]+f]], k:[o.k[0],1,o.k[3]], small:1}) }
    } else res.push(o)
  }
  return res
}
// all joints are bent by the same field, so neighbours stay parallel and cracks fit
const warp = (p,s) => { const a = pn(p*.55, s*.55, 3.1), b = pn(p*.55, s*.55, 9.7), c = pn(p*2.1, s*2.1, 5.3), d = pn(p*2.1, s*2.1, 7.9), e = pn(p*9, s*9, 1.3), f = pn(p*9, s*9, 2.6), k = Math.min(1, Math.abs(HW-Math.abs(p))*4+.4); const o = s > 52 ? sm(52, 72, s)*k : 0; return [p+(a*.15+c*.035)*k+e*.008+(o ? pn(p*1.05, s*1.05, 12.4)*.105*o : 0), s+b*.17+d*.04+f*.008+(o ? pn(p*1.05, s*1.05, 17.2)*.150*o : 0)] }      // o: on ridge and pillar the joints swing further, so that the paving is no grid
// outline of a slab: sides moved in by half a joint, corners rounded, M points at even distance (layout space, then bent)
function outline(o,R,M,seedless) {
  const c = o.c, n = c.length, L = []
  for (let i = 0;i < n;i++) { const a = c[i], b = c[(i+1)%n], dx = b[0]-a[0], dy = b[1]-a[1], l = Math.hypot(dx, dy); L.push({a, nx:-dy/l, ny:dx/l, dx:dx/l, dy:dy/l, g:o.g[i]}) }
  const V = L.map((e,i) => { const f = L[(i+n-1)%n], det = f.nx*e.ny-f.ny*e.nx, c1 = f.nx*f.a[0]+f.ny*f.a[1]+f.g, c2 = e.nx*e.a[0]+e.ny*e.a[1]+e.g; return [(c1*e.ny-c2*f.ny)/det, (f.nx*c2-e.nx*c1)/det] })
  const P = []; for (let i = 0;i < n;i++) { const p = V[i], a = V[(i+n-1)%n], b = V[(i+1)%n], la = Math.hypot(a[0]-p[0], a[1]-p[1]), lb = Math.hypot(b[0]-p[0], b[1]-p[1]), r = Math.min(o.r[i], la*.42, lb*.42), q = [p[0]+(a[0]-p[0])/la*r, p[1]+(a[1]-p[1])/la*r], z = [p[0]+(b[0]-p[0])/lb*r, p[1]+(b[1]-p[1])/lb*r]; for (let k = 0;k <= 6;k++) { const t = k/6, u = 1-t; P.push([u*u*q[0]+2*u*t*p[0]+t*t*z[0], u*u*q[1]+2*u*t*p[1]+t*t*z[1]]) } }
  const D = [0]; for (let i = 1;i <= P.length;i++) { const a = P[i-1], b = P[i%P.length]; D.push(D[i-1]+Math.hypot(a[0]-b[0], a[1]-b[1])) }
  const per = D[P.length]; if (typeof M === 'function') M = M(per); const O = new Float64Array(M*2); let j = 0
  for (let i = 0;i < M;i++) { const d = per*i/M; while (D[j+1] < d) j++; const a = P[j], b = P[(j+1)%P.length], k = (d-D[j])/Math.max(1e-9, D[j+1]-D[j]), w = o.flat ? [mix(a[0], b[0], k), mix(a[1], b[1], k)] : warp(mix(a[0], b[0], k), mix(a[1], b[1], k)); O[i*2] = w[0]; O[i*2+1] = w[1] }
  return {O, M, per}
}
const RF = [0,.10,.32,.62,1], RD = [1,.62,.27,.07,0]
// one slab as rings from the outline to its middle. up(x,s) = height of the untouched top. sink(verts) gets (x,s,u,uvx,uvy,edge). sp = distance of points
function body(o,sp,rings,up,emit) {
  const R = rng(o.seed), {O,M} = outline(o, R, per => Math.max(10, Math.round(per/sp))), N = new Float64Array(M*2); let cx = 0, cy = 0
  for (let i = 0;i < M;i++) { cx += O[i*2]/M; cy += O[i*2+1]/M; const a = (i+M-1)%M*2, b = (i+1)%M*2, dx = O[b]-O[a], dy = O[b+1]-O[a+1], l = Math.hypot(dx, dy) || 1; N[i*2] = -dy/l; N[i*2+1] = dx/l }
  const rot = o.rot, cs = Math.cos(rot)/1.8, sn = Math.sin(rot)/1.8, V = [], I = []
  const push = (x,y,u,ex,ey,e) => { const a = x+ex, b = y+ey; V.push(x, y, u, a*cs-b*sn+o.ou, a*sn+b*cs+o.ov, e); return V.length/6-1 }
  // the worn edge: wider and deeper where a piece broke off
  const W = new Float64Array(M); for (let i = 0;i < M;i++) { let k = .75+.5*pn(O[i*2]*6, O[i*2+1]*6, 21.5); for (const h of o.chips) { let d = Math.abs(i/M-h[0]); d = Math.min(d, 1-d)*o.per; k += h[2]*Math.exp(-((d/h[1])**4)) } W[i] = Math.max(.35, k) }
  let prev = null
  const ring = (n,f) => { const st = V.length/6; for (let i = 0;i < n;i++) f(i, n); const cur = {st, n}; if (prev) zip(prev, cur, I); prev = cur }
  ring(M, i => push(O[i*2]-N[i*2]*.004, O[i*2+1]-N[i*2+1]*.004, up(O[i*2], O[i*2+1])-o.thick, -N[i*2]*o.thick, -N[i*2+1]*o.thick, 1))
  const nb = rings, X = new Float64Array(M*2)
  for (let r = 0;r < nb;r++) { const q = nb === 1 ? 4 : Math.round(r*4/(nb-1)), rf = RF[q], rd = RD[q]
    ring(M, i => { const w = o.R*W[i]*rf, x = O[i*2]+N[i*2]*w, y = O[i*2+1]+N[i*2+1]*w; X[i*2] = x; X[i*2+1] = y; push(x, y, up(x, y)-o.E*Math.min(W[i], 2.6)*rd, 0, 0, 1-.75*rf) }) }
  let mr = 0; for (let i = 0;i < M;i++) mr += Math.hypot(X[i*2]-cx, X[i*2+1]-cy)/M
  const nr = Math.max(1, Math.round(mr/sp))
  for (let r = 1;r < nr;r++) { const f = r/nr, n = Math.max(6, Math.round(M*(1-f))); ring(n, i => { const q = i*M/n, a = q|0, k = q-a, b = (a+1)%M, x = mix(mix(X[a*2], X[b*2], k), cx, f), y = mix(mix(X[a*2+1], X[b*2+1], k), cy, f); push(x, y, up(x, y), 0, 0, .25*(1-f)**2) }) }
  const c = push(cx, cy, up(cx, cy), 0, 0, 0); for (let i = 0;i < prev.n;i++) I.push(prev.st+i, prev.st+(i+1)%prev.n, c)
  if (o.bottom) { const b = push(cx, cy, up(cx, cy)-o.thick, 0, 0, 1); for (let i = 0;i < M;i++) I.push((i+1)%M, i, b) }
  emit(V, I)
}
function zip(a,b,I) { let i = 0, j = 0; while (i < a.n || j < b.n) { const u = a.st+i%a.n, v = b.st+j%b.n; if (j >= b.n || i < a.n && (i+1)/a.n <= (j+1)/b.n+1e-9) { I.push(u, a.st+(i+1)%a.n, v); i++ } else { I.push(u, b.st+(j+1)%b.n, v); j++ } } }
function dress(o,R) {   // the character of one slab
  o.seed = R()*1e9|0; o.g = o.k.map(k => k === 1 ? .0015+R()*.004 : k === 2 ? -.16+R()*.42 : .004+R()*R()*.017); o.r = o.c.map((_,i) => { const n = o.c.length, cr = o.k[i] === 1 || o.k[(i+n-1)%n] === 1; return cr ? .012+R()*.02 : .035+R()*R()*.12 })
  o.R = .020+R()*.030; o.E = .009+R()*.014; if (o.c[0][1] > 60) { o.R *= 1.45; o.E *= 1.5 } o.thick = .15; o.rot = R()*6.283; o.ou = R()*7; o.ov = R()*7; o.tone = R(); o.per = 3; o.chips = []; for (let i = R()*3.4|0;i > 0;i--) o.chips.push([R(), .03+R()*.09, 1+R()*2.6])
  o.h = (R()+R()+R()-1.5)*.017; o.tx = (R()+R()-1)*.016; o.ty = (R()+R()-1)*.016; let x = 0, y = 0; for (const c of o.c) { x += c[0]/o.c.length; y += c[1]/o.c.length } o.x = x; o.y = y; if (y > 200) { const f = 1-sm(.3, 4.0, y-STRETCH[1][0]); o.h -= f*(.002+.010*R()); o.ty += f*(.003+.007*R()); o.tx += f*(R()-.5)*.016 } return o
}
// ---- soft indexed meshes with smooth normals
export class Buf {
  constructor() { this.p = []; this.uv = []; this.c = []; this.i = []; this.n = 0 }
  mesh(wind=1) {
    const n = this.n, p = new Float32Array(this.p), I = n < 65536 ? new Uint16Array(this.i) : new Uint32Array(this.i), N = new Float32Array(n*3)
    for (let k = 0;k < I.length;k += 3) { const a = I[k]*3, b = I[k+1]*3, c = I[k+2]*3, x = p[b]-p[a], y = p[b+1]-p[a+1], z = p[b+2]-p[a+2], u = p[c]-p[a], v = p[c+1]-p[a+1], w = p[c+2]-p[a+2], q = y*w-z*v, r = z*u-x*w, s = x*v-y*u; for (const e of [a, b, c]) { N[e] += q; N[e+1] += r; N[e+2] += s } }
    const Q = new Int16Array(n*4); for (let k = 0;k < n;k++) { const l = 32767/(Math.hypot(N[k*3], N[k*3+1], N[k*3+2]) || 1); for (let c = 0;c < 3;c++) Q[k*4+c] = N[k*3+c]*l }
    const g = new T.BufferGeometry; g.setAttribute('position', new T.BufferAttribute(p, 3)); g.setAttribute('normal', new T.BufferAttribute(Q, 4, true)); g.setAttribute('uv', new T.BufferAttribute(new Float32Array(this.uv), 2)); if (this.c.length) g.setAttribute('aC', new T.BufferAttribute(new Uint8Array(this.c), 4, true)); g.setIndex(new T.BufferAttribute(I, 1)); g.computeBoundingSphere(); return g
  }
}
// ---- the height map others can ask
const DU = .04, UW = 3.6, map = lines.map(l => { const ns = Math.ceil((l.b-l.a)/DU)+1, nt = Math.round(2*UW/DU)+1; return {l, ns, nt, h:new Float32Array(ns*nt).fill(-.035)} }); let filled = false
function raster(M,V,I) { for (let k = 0;k < I.length;k += 3) { const a = I[k]*6, b = I[k+1]*6, c = I[k+2]*6, X = [(V[a]+UW)/DU, (V[b]+UW)/DU, (V[c]+UW)/DU], Y = [(V[a+1]-M.l.a)/DU, (V[b+1]-M.l.a)/DU, (V[c+1]-M.l.a)/DU], d = (X[1]-X[0])*(Y[2]-Y[0])-(X[2]-X[0])*(Y[1]-Y[0]); if (Math.abs(d) < 1e-9) continue
  for (let j = Math.max(0, Math.ceil(Math.min(...Y)));j <= Math.min(M.ns-1, Math.max(...Y));j++) for (let i = Math.max(0, Math.ceil(Math.min(...X)));i <= Math.min(M.nt-1, Math.max(...X));i++) { const p = ((i-X[0])*(Y[2]-Y[0])-(X[2]-X[0])*(j-Y[0]))/d, q = ((X[1]-X[0])*(j-Y[0])-(i-X[0])*(Y[1]-Y[0]))/d; if (p < -1e-6 || q < -1e-6 || p+q > 1.000001) continue; const u = V[a+2]*(1-p-q)+V[b+2]*p+V[c+2]*q, e = j*M.nt+i; if (u > M.h[e]) M.h[e] = u } } }
// height of the stones above the plain road surface at s, t (m). 0 where there is no paving
export function roadU(s,t) {
  make(); const M = map.find(m => s >= m.l.a && s <= m.l.b); if (!M || Math.abs(t) > UW-DU) return 0
  const y = (s-M.l.a)/DU, x = (t+UW)/DU, i = Math.min(x|0, M.nt-2), j = Math.min(y|0, M.ns-2), a = x-i, b = y-j, e = j*M.nt+i, h = M.h; return (h[e]*(1-a)+h[e+1]*a)*(1-b)+(h[e+M.nt]*(1-a)+h[e+M.nt+1]*a)*b
}
// ---- build all slabs once
const CH = 8; let chunks = null
const rough = (s,t) => mix(.42, 1.15, sm(.35, 1.7, Math.abs(t)))*(s > 243 && s < 258 ? .55 : 1)*(1-.45*sm(172, 176, s)*(s < 190 ? 1 : 0))
const fine = s => s < 6 ? .11 : s < 13 ? .034 : s < 17 ? .048 : s < 30 ? .07 : .085
function make() {
  if (chunks) return chunks; chunks = []
  lines.forEach((l,li) => {
    const R = rng(4100+li), S = layout(l.a, l.b, R).map(o => dress(o, R)), n = Math.ceil((l.b-l.a)/CH), C = Array.from({length:n}, (_,i) => ({a:l.a+i*CH, b:Math.min(l.b, l.a+(i+1)*CH), l, hi:new Buf, lo:new Buf}))
    for (const o of S) {
      const c = C[cl((o.y-l.a)/CH|0, 0, n-1)], k0 = rough(o.y, o.x), small = o.small ? .5 : 1
      const low = o.y > 60 ? (o.y > 200 && o.y < l.a+4.5 ? -.009 : -.006) : -1, up = (x,s) => { const v = up0(x, s); return v < low ? low+(v-low)*.1 : v }, up0 = (x,s) => o.h*k0*small+(x-o.x)*o.tx*k0*1.4+(s-o.y)*o.ty*k0*1.4+(pn(x*2.3+o.ou, s*2.3, 4.4)*.0075+pn(x*6+o.ov, s*6, 6.2)*.0042+Math.abs(pn(x*15, s*15, 8.8))*-.0030)*mix(.55, 1, k0)+.004
      const add = (B,sp,rg,ras) => body(o, sp, rg, up, (V,I) => {
        if (ras) raster(map[li], V, I); const b = B.n, q = [0, 0, 0]
        for (let i = 0;i < V.length;i += 6) { const s = cl(V[i+1], l.a, l.b+.06), x = V[i]*(l.W(s)+.42)/HW; l.put(s, x, V[i+2], q, 0); B.p.push(q[0], q[1], q[2]); B.uv.push(V[i+3], V[i+4]); const gr = l.a > 100 ? .74*(1-sm(.8, 7.0, s-l.a+x*.22+1.3*pn(x*.9, s*.9, 6.6))) : 0; B.c.push(o.tone*255*(1-.7*gr), Math.max(V[i+5], gr)*255, 255*(1-sm(.25, 1.5, Math.abs(x)))*(1-gr), o.seed&255) }
        for (const i of I) B.i.push(i+b); B.n += V.length/6 })
      add(c.hi, fine(o.y), o.y > 6 && o.y < 17 ? 5 : 4, 1); add(c.lo, .24, 2)
    }
    chunks.push(...C)
  })
  filled = true; return chunks
}
// ---- materials
const NEED = ['road/granite_c', 'road/granite_n']
export const STONE = `
const mat3 RO=mat3(.36,.48,-.8,-.8,.6,0.,.48,.64,.6);
// old granite. q = place in the picture (1.8 m = 1), tone = 0..1 own colour of the stone, wear = 0..1 how much edge
vec3 granite(vec4 c,float tone,float big){vec3 a=c.rgb;float l=dot(a,vec3(.33));a=mix(vec3(l)*vec3(1.02,1.,.965),a,.45);a*=mix(vec3(.50,.50,.515),vec3(.84,.805,.745),tone)*mix(.8,1.15,big);return a;}
// rosettes of lichen on p (m): x = cover, y = kind 0..1, z = place inside (0 middle, 1 rim)
vec3 lichen(vec2 p,float sd,float k,float many){p+=vec2(n2(p*31.+sd)-.5,n2(p*31.+sd+50.)-.5)*.055+vec2(n2(p*90.),n2(p*90.+20.))*.014;p*=15.;float ld=1.,li=0.;for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++){vec2 g=floor(p)+vec2(i,j);vec2 o=h22(g+sd);float r=.10+.44*h21(g*1.7+sd)*h21(g*2.9+sd),e=length(g+o-p)+(k-.5)*.45;if(h21(g+7.3+sd)<many){float q=e/r;if(q<ld){ld=q;li=h21(g+3.1);}}}return vec3(smoothstep(1.,.82,ld),li,ld);}
vec3 lichC(vec3 l,float k){vec3 c=mix(vec3(.30,.31,.25),vec3(.44,.43,.36),k);return mix(c,vec3(.36,.27,.07),step(.86,l.y))*mix(.75,1.1,smoothstep(.3,.95,l.z));}
// the grain of granite near the eye: light and dark crystals, small pits. x = factor on the colour, y = height (0..1), fades where it gets smaller than a pixel
vec2 grain(vec3 W,float px){float a=n3(W*46.),b=n3(W*118.+7.),f1=1.-smoothstep(.35,1.3,px*46.),f2=1.-smoothstep(.35,1.3,px*118.);float pit=smoothstep(.66,.80,a*.55+b*.45)*f1;return vec2((1.+(a-.5)*.55*f1+(b-.5)*.75*f2)*(1.-.45*pit),((a-.5)*f1+(b-.5)*.5*f2)-pit*.8);}
vec3 mossC(float n,float m){return ${REAL ? 'mix(vec3(.026,.031,.011),mix(vec3(.088,.100,.036),vec3(.165,.128,.070),m),n)' : 'mix(vec3(.040,.046,.011),mix(vec3(.125,.128,.022),vec3(.215,.165,.036),m),n)'};}
`+(REAL ? KIT : '')
let stoneT = null
async function maps(ctx) { return stoneT ||= (async () => { const [c,n] = await ctx.texs(...NEED); return {tC:{value:c}, tN:{value:n}} })() }
export async function slabMat(ctx,o={}) {
  const u = await maps(ctx)
  return mat({name:'slab', color:true, uni:{...u, ...o.uni}, vert:o.vert || '', wvert:o.wvert || '', vdecl:o.vdecl || '', shroud:o.shroud || null, decl:'uniform sampler2D tC,tN;'+STONE, frag:REAL ? SLAB(o.damp) : `
vec4 c=texture(tC,vU),m=texture(tN,vU),d=texture(tN,vU*3.1+.37);float sd=vC.a*37.,edge=vC.g,worn=vC.b;vec3 W=RO*vP;float big=n3(W*.8),mid=n3(W*3.1),k=n3(W*8.)*.6+n3(W*25.)*.4;
alb=granite(c,vC.r,big);vec3 t=un(m);t.xy=t.xy*mix(1.25,.95,worn)+(d.xy*2.-1.)*mix(.62,.42,worn);ro=mix(.80,.96,m.b)-.10*worn;ao=m.a;
alb*=mix(vec3(1.),mix(vec3(.93,.985,1.07),vec3(1.09,.985,.87),fract(sd*3.7)),.75);                       // every stone from another place in the hill
float st=smoothstep(.50,.72,mid*.6+big*.45);alb*=mix(1.,.60,st*(1.-.6*worn));alb*=1.+.14*worn;alb=mix(vec3(dot(alb,vec3(.33))),alb,.55)*vec3(.98,.965,.96);                       // stains where water stands, paler where feet and wheels went
vec3 li=lichen(vU*1.8,sd,k,.30);float lm=li.x*smoothstep(.42,.62,big*.6+mid*.5)*(1.-.85*worn);alb=mix(alb,lichC(li,k),lm*mix(.3,.8,k));
float hc=1.;if(fract(sd*5.3)<.42){vec2 z=(vU+vec2(n2(vU*9.+sd),n2(vU*9.+sd+40.))*.10+vec2(n2(vU*41.),n2(vU*41.+9.))*.016);float an=sd*2.1,x=z.x*cos(an)+z.y*sin(an);float q=abs(fract(x*1.35+.5+sd)-.5)/1.35*1.8;hc=smoothstep(.0,.0035+.003*k,q);}      // hair cracks through some stones
float dirt=smoothstep(.55,1.15,edge*.9+k*.45-.10);alb*=mix(vec3(1.),vec3(.46,.40,.31),dirt*.70);alb*=mix(.22,1.,hc);
vec2 gr=grain(W,length(fwidth(W)));alb*=gr.x;N=tnorm(G,vP,vU,t);N=bump(N,vP,lm*.0009+hc*.0028+gr.y*.0022);
float ms=smoothstep(${o.damp > 2 ? '.50,.74' : '.62,.84'},edge*.46+k*.58+(n3(W*1.1+31.)-.5)*1.05-.1*c.a+.10*(1.-hc)-.12*worn);vec3 mo=mossC(k,n2(vP.xz*3.));alb=mix(alb,mo,ms);ro=mix(ro,.95,ms);ao*=1.-.4*edge*edge;
float wet=smoothstep(.50,.66,n3(W*vec3(.55)+9.)*.62+mid*.30+(1.-worn)*.06)*(1.-ms);alb*=mix(1.,.74,wet);ro=mix(ro,.46,wet*.85);${o.damp ? `
// ridge and pillar: every stone has its own colour, and the damp ones are dark, smooth and take the light of the sky (still no water on the road)
float q0=fract(sd*7.31),q1=fract(sd*2.17);vec3 flat_=mix(vec3(.205,.190,.172),vec3(.370,.332,.285),vC.r)*mix(.85,1.12,big)*mix(.62,1.,smoothstep(.95,.30,edge));alb=mix(alb,flat_*mix(1.,.30,1.-hc),${o.damp === 2 ? '.15' : '.58'}*(1.-ms)*(1.-lm));
alb*=mix(vec3(1.),mix(${o.damp === 2 ? '.52,1.22' : '.70,1.18'},q0)*mix(vec3(.88,.97,1.12),vec3(1.14,.98,.84),q1),1.-ms);
float dp=smoothstep(${o.damp > 2 ? '.24,.48' : '.36,.58'},n3(W*.42+19.)*.52+mid*.22+fract(sd*4.3)*.34)*(1.-ms)*(1.-.5*lm),film_=dp*(1.-smoothstep(.35,.95,edge))*smoothstep(${o.damp === 2 ? '.40,.60' : o.damp > 2 ? '.14,.40' : '.18,.46'},k*.45+mid*.55+.10*worn);      // film_ = the skin of water that is left where the stone is smooth
{float mac=n3(W*2.3+sd)*.58+n3(W*5.7+sd*2.)*.42,bl=smoothstep(.55,.70,n3(W*3.4+sd*3.)*.6+n3(W*9.+sd)*.4);alb*=mix(1.,mix(.46,1.30,smoothstep(.30,.68,mac)),${o.damp === 2 ? '.95' : '.50'}*(1.-ms));alb=mix(alb,alb*vec3(.42,.40,.40),bl*${o.damp === 2 ? '.75' : '.35'}*(1.-ms));alb*=mix(1.,.70,smoothstep(.12,.55,edge)*(1.-ms));}      // stains as large as a hand: they stay in the picture when the road is blurred by speed
alb*=mix(${o.damp === 2 ? '.80,.52' : '1.28,.78'},dp);
{float L_=dot(alb,vec3(.3,.5,.2));alb*=pow(1.+pow(L_/${o.damp === 2 ? '.17' : '.18'},3.),-.3333);}      // no stone is paler than this: in full sun it stays under 235,190,150 and keeps its drawing
// hewn by hand: soft humps and hollows that the low sun draws
{float r1=n3(W*4.6+sd),r2=n3(W*11.+sd),r3=n3(W*27.),rf_=1.-smoothstep(.02,.07,length(fwidth(W)));N=bump(N,vP,((r1-.5)*.0125+(r2-.5)*.0062+(r3-.5)*.0030*rf_)*${o.damp === 2 ? '1.0' : '.62'}*(1.-.6*film_)*(1.-.5*ms));alb*=mix(1.,.72+.50*r2,.6)*mix(1.,.84+.30*r3,rf_);}ro=mix(ro,mix(.24,.42,k*.6+mid*.4),dp*(.62+.38*worn));N=normalize(mix(N,G,dp*.42+film_*.44));cc=.95*film_;{float mw=film_*(${o.damp > 2 ? '.30+.68*smoothstep(.25,.75,fract(sd*1.9))' : '.55+.35*fract(sd*1.9)'});met=mw*${o.damp > 2 ? '.95' : '.78'};alb=mix(alb,(${o.damp > 2 ? 'vec3(.76,.67,.65)' : 'vec3(.285,.265,.265)'}+alb*.30)*mix(.75,1.15,k),mw);ro=mix(ro,${o.damp > 2 ? '.10+.16*k' : '.20+.14*k'},film_);}${o.damp > 2 ? 'alb*=mix(vec3(1.22,1.06,.90),vec3(1.),film_);' : ''}      // wet stone is a dark mirror: most of its light is the sky, the gates and the bike, hardly any its own colour
// where the road mirrors the low sun (left in front of him) the stone would burn out to one cream sheet: there it is rough, dry and darker, so joints and humps stay
{float glz=pow(sat(dot(reflect(normalize(vP-uCam),G),uSun)),4.);glz=smoothstep(.05,.75,glz);ro=mix(ro,max(ro,.93),glz);cc*=1.-glz;met*=1.-.85*glz;alb*=mix(1.,.50,glz);${o.damp === 2 ? 'float pz=smoothstep(.40,.62,n3(W*1.05+sd*5.)*.6+mid*.4);alb*=mix(1.,mix(.62,1.16,pz),glz);alb=mix(alb,vec3(dot(alb,vec3(.33)))*vec3(1.02,1.,.97),.35*glz);' : ''}}` : ''}`})      // patches that are still damp from the night: darker, and they take the light of the sky
}
export async function rockMat(ctx,o={}) {   // blocks and edge stones: mapped from three sides. aI = seed, moss 0..1, tone, size (m per unit)
  const u = await maps(ctx)
  return mat({name:'block', color:!!o.color, shroud:o.shroud || null, uni:{...u, ...o.uni}, decl:'uniform sampler2D tC,tN;'+STONE, vert:o.vert || '', wvert:o.wvert || '', vdecl:o.vdecl || '', frag:`
vec3 q=vP*.62+vI.x*vec3(13.1,7.7,5.3);vec3 w=triW(G);vec4 c=triT(tC,q,w),m=triT(tN,q,w);float k=n3(vP*8.)*.6+n3(vP*25.)*.4,big=n3(vP*1.3+vI.x*9.);
alb=granite(c,vI.z,big);alb=mix(vec3(dot(alb,vec3(.33))),alb,.70)*${o.warm === 2 ? 'vec3(.80,.755,.69)' : o.warm ? 'vec3(.98,.865,.715)' : 'vec3(.84,.855,.885)'};N=triN(tN,q,G,w,1.3);N=triN(tN,q*3.3+.4,N,w,.5);ro=mix(.80,.96,m.b);ao=m.a;
vec3 W=RO*vP;vec3 Wv=W+(vec3(n3(W*3.),n3(W*3.+7.),n3(W*3.+15.))-.5)*.22;vec2 gr=grain(W,length(fwidth(W)));alb*=gr.x;float ft=1.-smoothstep(.012,.05,length(fwidth(W))),f1=abs(n3(Wv*4.3+vI.x*11.)-.5)*2.,f2=abs(n3(Wv*11.+vI.x*5.)-.5)*2.,crk=(1.-smoothstep(.0,.045,abs(n3(Wv*1.9+vI.x*23.)-.5)))*smoothstep(.50,.62,n3(W*1.4+vI.x*3.));     // broken faces with sharp creases, and a few long cracks
N=bump(N,vP,(min(f1,.55)*.011+min(f2,.6)*.0045-crk*.006)*ft+gr.y*.0026);ao*=mix(1.,.55,(1.-smoothstep(.0,.16,f1))*.6*ft);alb*=mix(1.,.30,crk*.85)*mix(.86,1.08,smoothstep(.05,.5,f1));
float st=n3(W*2.7+3.)*.6+n3(W*.9)*.4;alb*=mix(1.,.52,smoothstep(.46,.66,st));float str=n2(vec2(dot(vP.xz,vec2(.8,.6))*9.+vI.x*30.,vP.y*.7));alb*=mix(1.,.66,smoothstep(.5,.8,str)*(1.-abs(G.y))*.8);          // stains, and dark streaks where rain runs down
vec2 lp=abs(G.y)>.6?vP.xz:abs(G.x)>.6?vP.zy:vP.xy;vec3 li=lichen(lp,floor(vI.x*19.),k,.34);float lm=li.x*smoothstep(.40,.60,n3(W*1.7+9.));alb=mix(alb,lichC(li,k)*.85,lm*mix(.25,.7,k));N=bump(N,vP,lm*.0006);
float ms=smoothstep(.55,.78,vI.y*.75+G.y*.32+k*.42-.32+(big-.5)*.55-.12*c.a);alb=mix(alb,mossC(k,n3(vP*3.)),ms);ro=mix(ro,.95,ms);${REAL ? BLOCK : ''}`})
}
// ---- a rough hewn block, about 1 x 1 x 1 m around 0 (scale it): round box, broken flats, knocks. n = points per edge
export function block(seed,n=14,{pow=7,amp=.05,cuts=4,near=.42,far=.58}={}) {
  const R = rng(seed), B = new Buf, seen = new Map, off = R()*50, cut = []; for (let i = 0;i < cuts;i++) { const a = new T.Vector3(R()*2-1, R()*2-1, R()*2-1).normalize(); cut.push([a, near+R()*(far-near)]) }
  const v = new T.Vector3, pt = (x,y,z) => { const key = `${Math.round(x*1e4)},${Math.round(y*1e4)},${Math.round(z*1e4)}`; if (seen.has(key)) return seen.get(key); v.set(x, y, z); const l = (Math.abs(x)**pow+Math.abs(y)**pow+Math.abs(z)**pow)**(1/pow); v.multiplyScalar(.5/l)
    for (const [a,d] of cut) { const e = v.dot(a)-d*(1+.1*pn(v.x*5+off, v.y*5, v.z*5)); if (e > 0) v.addScaledVector(a, -e*.92) }
    const m = pn(v.x*2.2+off, v.y*2.2, v.z*2.2)*amp+pn(v.x*6+off, v.y*6, v.z*6)*amp*.42-Math.abs(pn(v.x*14+off, v.y*14, v.z*14))*amp*.3; v.multiplyScalar(1+m*2); B.p.push(v.x, v.y, v.z); B.uv.push(x, z); seen.set(key, B.n); return B.n++ }
  for (let f = 0;f < 6;f++) for (let i = 0;i < n;i++) for (let j = 0;j < n;j++) { const g = (a,b) => { a = Math.tan((a/n*2-1)*.7854); b = Math.tan((b/n*2-1)*.7854); const s = f&1 ? 1 : -1; return f < 2 ? pt(s, a*s, b) : f < 4 ? pt(b, s, a*s) : pt(a*s, b, s) }, a = g(i, j), b = g(i+1, j), c = g(i+1, j+1), d = g(i, j+1); B.i.push(a, b, c, a, c, d) }
  return B.mesh()
}
// ---- a hewn stone in real metres, middle at 0: flat faces, edges worn by bev, knocked off here and there (chip), faces uneven by amp. skip: faces nobody sees ('-y' = below)
export function hewn(seed,[sx,sy,sz],step=.04,{bev=.018,amp=.006,chip=.07,skip=['-y'],few=0}={}) {
  const R = rng(seed), B = new Buf, seen = new Map, o1 = R()*60, H = [sx/2, sy/2, sz/2], F = [[0,1,2,1],[0,1,2,-1],[1,2,0,1],[1,2,0,-1],[2,0,1,1],[2,0,1,-1]], nm = ['x','y','z']
  const rows = h => { const r = (few ? [0, 1.7] : [0, .3, .8, 1.7]).map(k => k*bev), n = Math.max(1, Math.round((2*h-3.4*bev)/step)), L = r.map(x => -h+x); for (let i = 1;i < n;i++) L.push(mix(-h+1.7*bev, h-1.7*bev, i/n)); return L.concat(r.reverse().map(x => h-x)) }
  const pt = P => { const key = P.map(v => Math.round(v*2e4)).join(); if (seen.has(key)) return seen.get(key)
    const n1 = pn(P[0]*3.1+o1, P[1]*3.1, P[2]*3.1), n2 = pn(P[0]*8+o1, P[1]*8, P[2]*8), n3 = pn(P[0]*21+o1, P[1]*21, P[2]*21), b = Math.min(bev*(.8+.5*n2)+chip*(Math.max(0, n1*.8+n2*.5-.16)**1.4)*1.5, .45*Math.min(sx, sy, sz)), q = P.map((v,i) => cl(v, -H[i]+b, H[i]-b)), d = P.map((v,i) => v-q[i]), l = Math.hypot(...d) || 1, k = b+amp*(n1*1.5+n2*.9+n3*.45-Math.abs(pn(P[0]*37+o1, P[1]*37, P[2]*37))*.5)
    for (let i = 0;i < 3;i++) B.p.push(q[i]+d[i]/l*k); B.uv.push(P[0], P[2]); seen.set(key, B.n); return B.n++ }
  for (const [n,u,v,sg] of F) { if (skip.includes((sg < 0 ? '-' : '+')+nm[n])) continue; const U = rows(H[u]), V = rows(H[v]); for (let i = 0;i < U.length-1;i++) for (let j = 0;j < V.length-1;j++) { const g = (a,b) => { const P = [0, 0, 0]; P[n] = sg*H[n]; P[u] = U[a]; P[v] = V[b]; return pt(P) }, a = g(i, j), b = g(i+1, j), c = g(i+1, j+1), d = g(i, j+1); if (sg > 0) B.i.push(a, b, c, a, c, d); else B.i.push(a, c, b, a, d, c) } }
  return B.mesh()
}
// ---- many things along the road, near ones fine, far ones coarse. shapes: [{hi, lo}], items: [{k: shape, s, m: Matrix4, a: [4 numbers]}] sorted by s. reach = metres ahead for hi and lo
export class Along {
  constructor(shapes,items,M,{near=24,far=130,name='',casc=[7,6]}={}) {
    this.group = new T.Group; this.near = near; this.far = far; this.key = null; this.sets = []
    shapes.forEach((g,k) => { const L = items.filter(o => o.k === k); if (!L.length) return
      for (const w of ['hi', 'lo']) { if (!g[w]) continue; const q = g[w].clone(), a = new T.InstancedBufferAttribute(new Float32Array(L.length*4), 4), I = new T.InstancedMesh(q, M, L.length); q.setAttribute('aI', a); I.frustumCulled = false; I.count = 0; I.visible = false; I.name = name+' '+w; I.userData.casc = casc[w === 'hi' ? 0 : 1]; this.group.add(I); this.sets.push({I, a, L, hi:w === 'hi', only:!g.lo}) } })
  }
  see(s) { const c = Math.floor(s/3)*3-4; if (c === this.key) return; this.key = c
    for (const {I,a,L,hi} of this.sets) { let n = 0; for (const o of L) { const d = o.s-c, near = d > -4 && d < this.near, ok = hi ? near : !near && d > -12 && d < this.far; if (!ok) continue; I.setMatrixAt(n, o.m); a.setXYZW(n, ...o.a); n++ } I.count = n; I.visible = n > 0; I.instanceMatrix.needsUpdate = true; a.needsUpdate = true } }
}
const X = new T.Vector3, Y = new T.Vector3, ZZ = new T.Vector3, PP = new T.Vector3, QQ = new T.Quaternion, Q2 = new T.Quaternion, EE = new T.Euler, SS = new T.Vector3, BM = new T.Matrix4
// place at s, t, u, turned by yaw, pitch, roll against the road, size sx sy sz
export function placed(s,t,u,yaw,pit,rol,sx,sy,sz) { const o = K.at(s, t, u); X.set(...o.r); Y.set(...o.n); ZZ.set(-o.f[0], -o.f[1], -o.f[2]); BM.makeBasis(X, Y, ZZ); QQ.setFromRotationMatrix(BM).multiply(Q2.setFromEuler(EE.set(pit, yaw, rol, 'YXZ'))); return new T.Matrix4().compose(PP.set(o.x, o.y, o.z), QQ, SS.set(sx, sy, sz)) }
function edges() {
  const R = rng(222), out = [], rub = [], gate = s => K.GATES.some(g => g.hw < 3.3 && Math.abs(g.s-s) < .95)
  for (const [a,b] of STRETCH) for (const sd of [-1, 1]) {
    let s = Math.max(a+20, a)+R(); if (a > 100) s = a+4.4
    while (s < b-1.2) { const low = sd < 0 && s > 77 && s < 126 ? .42 : 1                          // low: here the film looks down over the left edge
      const ridge = a > 100 ? 1 : sm(66, 90, s), len = mix(.42, 1.45, R()**1.25), here = R() < mix(.42, .84, ridge)*(pn(s*.19, sd*7.7) > -.28 ? 1 : .22), w = .32+.16*R()+.14*len*R(), h = (.10+.34*R()**1.4+.10*len)*(R() < .15 ? 1.35 : 1)*low
      if (here && !gate(s+len/2)) { const o = K.at(s+len/2), t = sd*(o.w+.16+w/2+R()*.12), sink = .13+.05*R(); out.push({k:R()*8|0, s:s+len/2, m:placed(s+len/2, t, h/2-sink+.03, (R()-.5)*.55+Math.PI/2+(R() < .5 ? Math.PI : 0), (R()-.5)*.26, (R()-.5)*.24, len*1.10, h+sink, w*1.12), a:[R(), .58+.50*R(), .05+.80*R(), 0]})
        if (R() < .16*ridge && h < .36 && low === 1) { const l2 = len*.6; out.push({k:R()*8|0, s:s+len/2, m:placed(s+len/2+(R()-.5)*.2, t+sd*(R()-.3)*.12, h-.02+.09, (R()-.5)*.9+Math.PI/2, (R()-.5)*.2, (R()-.5)*.3, l2, .24, w*.8), a:[R(), .3+.5*R(), R(), 0]}) } }
      s += len*(here ? 1.02 : .8)+.03+R()*R()*.35
    }
    // broken bits and gravel along both sides
    const n = Math.round((b-a)*9); for (let i = 0;i < n;i++) { const s = a+(b-a)*R(), w = K.at(s).w, z = .022+.11*R()**4, t = sd*(w+.42-.30*R()**1.5+.75*R()*R()); if (gate(s) && Math.abs(Math.abs(t)-2.85) < .5) continue; if ((s > 190 || b-s < 11) && Math.abs(t) > w+(b-s < 11 ? .15 : .5)) continue;
      let u = Math.max(roadU(s, t), -.03); if (s < 184) { const o = K.at(s, t); if (Math.abs(t) > w+.4) u = Math.max(-.14, Math.min(.1, landY(o.x, o.z)-o.y)) } rub.push({k:R()*5|0, s, m:placed(s, t, u+z*.18, R()*6.28, R()*6.28, R()*6.28, z*(1+R()*.7), z*.75, z*(.7+.5*R())), a:[R(), .25*R(), R(), 0]}) }
  }
  if (REAL) { const Q = rng(9091); for (const [a,b] of STRETCH) for (const sd of [-1, 1]) for (let i = 0, n = Math.round((b-a)*34);i < n;i++) { const s = a+(b-a)*Q(), w = K.at(s).w, z = .016+.062*Q()**3.2, t = sd*(w+.42-1.15*Q()**2.2+.55*Q()*Q()), c = pn(s*.55, sd*4.1+t*.6, 5.5); if (Q() > .35+1.5*c || gate(s) && Math.abs(Math.abs(t)-2.85) < .5 || (s > 190 || b-s < 11) && Math.abs(t) > w+.1) continue; let u = Math.max(roadU(s, t), -.03); if (s < 184) { const o = K.at(s, t); if (Math.abs(t) > w+.4) u = Math.max(-.14, Math.min(.1, landY(o.x, o.z)-o.y)) } rub.push({k:Q()*5|0, s, m:placed(s, t, u+z*.16, Q()*6.28, Q()*6.28, Q()*6.28, z*(1+Q()*.7), z*.7, z*(.7+.5*Q())), a:[Q(), .15*Q(), Q(), 0]}) } }      // look b: gravel lies in heaps along both sides
  // where the paving of the pillar begins: loose blocks, half in the earth, and broken bits
  const a0 = STRETCH[1][0], lie = (s,t) => { const o = K.at(s, t); return Math.max(landY(o.x, o.z)-o.y, s > a0+.4 ? roadU(s, t) : -.3) }
  // (the loose blocks that lay on the edge are gone: they raced through the lower quarter of the landing like bricks. Three large mossy ones sit deep in the ground at the sides, see `big`)
  for (let i = 0;i < 230;i++) { const s = a0+.5+6.5*R()**1.3, t = (R()*2-1)*3.1, z = (.016+.062*R()**3)*(Math.abs(t) < .7 ? .55 : 1); rub.push({k:R()*5|0, s, m:placed(s, t, lie(s, t)+z*.15, R()*6.28, R()*6.28, R()*6.28, z*(1+R()*.8), z*.75, z*(.7+.5*R())), a:[R(), .3*R(), R(), 0]}) }
  // boulders right behind the last gate of the first row, as in picture 01: the right one is the big one. s, t, width, height, depth, turn
  const big = [[18.3,3.95,2.35,1.95,2.0,.4],[19.9,4.30,1.2,1.5,1.2,2.6],[16.2,3.72,.80,.62,.80,1.1],[15.2,4.75,.95,.95,.9,3.1],[17.9,3.35,.55,.40,.55,.9],[15.9,-3.85,1.0,.80,.9,2.2],[17.0,-3.55,.62,.46,.6,.3],[17.0,-4.75,1.15,.95,1.0,4.0]].map(([s,t,w,h,d,a],i) => { const o = K.at(s, t); return {k:i%4, s, m:placed(s, t, landY(o.x, o.z)-o.y+h*.30, a, .10*Math.sin(i*2.1), .12*Math.cos(i*1.3), w, h, d), a:[(i*.37)%1, .62+.2*((i*.61)%1), .25+.5*((i*.43)%1), 0]} })
  // the wide gates of the slope stand beside the paving on falling ground: field stones and moss round every foot
  const R3 = rng(5177); for (const g of K.GATES) if (g.hw > 3.5) for (const sd of [-1, 1]) for (let i = 0;i < 9;i++) { const a = (i+.7*R3())/9*6.283, r = .66+.34*R3(), ds = Math.sin(a)*r, dt = Math.cos(a)*r, s = g.s+ds, t = sd*g.hw+dt, o = K.at(s, t), w = (.20+.42*R3()**1.4)*(Math.abs(t) < 3.15 ? .6 : 1), h = w*(.5+.3*R3()); out.push({k:R3()*8|0, s, m:placed(s, t, Math.min(.02, landY(o.x, o.z)-o.y)+h*.14, R3()*6.28, (R3()-.5)*.4, (R3()-.5)*.4, w*1.3, h, w), a:[R3(), .70+.35*R3(), .2+.6*R3(), 0]}) }
  // an outcrop under the former tree spur at s 88, which is open from below: [s, t, height of the middle below the road, width, height, depth, turn]
  for (const [s,t,y,w,h,d,a] of [[89.0,-4.7,-2.75,2.9,6.3,3.2,.5],[88.2,-5.6,-2.15,3.3,5.8,3.1,1.9],[90.0,-6.0,-2.5,3.0,5.8,3.0,3.0]]) big.push({k:big.length%4, s, m:placed(s, t, y, a, .05, -.06, w, h, d), a:[(big.length*.37)%1, .55, .35, 0]})
  // two round mossy rocks over the thin open crests of ridge.bin at s 88 to 90 (they looked like a brown box with a hole at 4.4 to 4.5 s)
  for (const [s,t,y,w,h,d,a] of [[89.9,-4.45,-.42,3.5,2.9,3.3,.9],[89.1,-6.1,-.60,3.6,3.2,3.4,2.6],[87.6,-5.2,-1.0,2.6,2.4,2.6,4.4]]) big.push({k:big.length%4, s, m:placed(s, t, y, a, .08, -.05, w, h, d), a:[(big.length*.37)%1, .92, .30, 0]})
  // the smooth wall under the platform on the left at s 176 (6.5 to 7.3 s: a pale box beside him): broken rock in front of it
  for (const [s,t,y,w,h,d,a] of [[176.3,-8.5,-1.15,2.0,2.3,2.2,.4],[175.9,-7.2,-1.5,2.3,2.9,1.9,2.1],[176.8,-9.1,-2.7,2.4,3.0,2.6,3.6],[175.7,-8.1,-3.2,2.6,3.2,2.0,5.0],[175.5,-6.5,-3.0,2.4,4.0,1.9,1.2],[176.2,-8.9,-5.2,3.4,4.4,2.6,2.8],[175.6,-7.0,-5.6,3.0,4.6,2.0,4.4],[176.2,-5.9,-.95,1.5,1.5,1.4,1.0]]) big.push({k:big.length%4, s, m:placed(s, t, y, a, .10*Math.sin(s*9), .10*Math.cos(t*5), w, h, d), a:[(big.length*.37)%1, .60, .42, 0]})
  // rocks that close the gap between the road and the spur on the right at s 66 to 74 (a bright hole of cloud, 3.8 s): s, t, width, height, depth, turn
  for (const [s,t,w,h,d,a] of [[67.2,5.3,1.9,1.9,1.7,.7],[69.6,5.5,2.5,2.7,2.1,2.3],[72.0,5.9,2.7,3.5,2.4,4.1],[73.6,7.1,2.6,4.0,2.5,1.2]]) { const o = K.at(s, t); big.push({k:big.length%4, s, m:placed(s, t, landY(o.x, o.z)-o.y+h*.28, a, .07, -.05, w, h, d), a:[(big.length*.37)%1, .84, .40, 0]}) }
  for (const [s,t,w,h,d,a] of [[1.3,-4.15,1.9,1.15,1.5,.6],[3.4,-3.95,1.2,.80,1.0,2.2],[2.1,4.05,2.1,1.25,1.6,1.3]]) { const o = K.at(a0+s, t); big.push({k:big.length%4, s:a0+s, m:placed(a0+s, t, landY(o.x, o.z)-o.y-h*.06, a, .06, -.05, w, h, d), a:[(big.length*.37)%1, .86, .40, 0]}) }
  const by = (a,b) => a.s-b.s; return [out.sort(by), rub.sort(by), big.sort(by)]
}
// the ends of the two take-offs: courses of rough blocks under the edge and along both flanks
function walls() {
  const R = rng(333), out = []
  for (const id of ['kick1', 'kick2']) {
    const Z = K.zone(id), e = Z.b-1e-3, w = K.at(e).w+.34
    for (let row = 0;row < 7;row++) { const h = .40, u = -.16-h*(row+.5); let t = -w-.1+R()*.3
      while (t < w) { const l = Math.min(.45+R()*.75, w+.25-t); if (l < .25) break; out.push({k:R()*8|0, s:e, m:placed(e-.24+(R()-.5)*.12+row*.03, t+l/2, u+(R()-.5)*.03, (R()-.5)*.06, (R()-.5)*.05, (R()-.5)*.04, l*1.03, h*1.06, .62+R()*.2), a:[R(), .15+.6*R(), .1+.8*R(), 0]}); t += l } }
    for (const sd of [-1, 1]) for (let row = 0;row < 6;row++) { let s = Z.a+row*0+R()*.4+.4; while (s < e-.35) { const l = .5+R()*.7, hw = K.at(Math.min(s+l/2, e)).w+.20, h = .40; if (s+l > e+.02) break; out.push({k:R()*8|0, s:s+l/2, m:placed(s+l/2, sd*(hw+(R()-.5)*.1), -.13-h*(row+.5)+(R()-.5)*.03, Math.PI/2+(R()-.5)*.07, (R()-.5)*.05, (R()-.5)*.05, l*1.03, h*1.05, .5), a:[R(), .3+.6*R(), .1+.8*R(), 0]}); s += l } }
  }
  return out.sort((a,b) => a.s-b.s)
}
// ---- for skyroad.js: loose slabs. geometries: slabs with their top at y = 0 (uneven by a few mm), about 1.05 x .75 m, .16 thick, x = across, z = along; blocks: rough hewn cubes of 1 m; materials {slab (needs no aI), block (aI = seed, moss 0..1, tone 0..1, -)}
export async function slabParts(ctx) {
  const R = rng(909), slabs = []
  for (let k = 0;k < 12;k++) {
    const w = .8+R()*.6, h = .55+R()*.4, j = () => (R()-.5)*.09, o = dress({c:[[-w/2+j(),-h/2+j()],[w/2+j(),-h/2+j()],[w/2+j(),h/2+j()],[-w/2+j(),h/2+j()]], k:[0,0,0,0]}, R); o.flat = 0; o.bottom = 1; o.thick = .16
    const B = new Buf; body(o, .055, 4, (x,s) => pn(x*2.3+k*9, s*2.3, 4.4)*.007+pn(x*6+k*5, s*6, 6.2)*.004, (V,I) => { for (let i = 0;i < V.length;i += 6) { B.p.push(V[i], V[i+2], -V[i+1]); B.uv.push(V[i+3], V[i+4]); B.c.push(o.tone*255, V[i+5]*160, 90, o.seed&255) } B.i.push(...I); B.n = V.length/6 }); const g = B.mesh(); g.userData = {w, h, thick:.16}; slabs.push(g)
  }
  return {slabs, blocks:[1,2,3,4,5,6].map(i => block(500+i, 12)), materials:{slab:await slabMat(ctx), block:await rockMat(ctx)}, geometries:slabs}
}
export async function build(ctx) {
  const group = new T.Group, C = make(), M0 = await slabMat(ctx), M1 = await slabMat(ctx, {damp:1}), M2 = await slabMat(ctx, {damp:2}), M3 = await slabMat(ctx, {damp:3})   // M3 = the two ramps
  for (const c of C) for (const k of ['hi', 'lo']) { const m = c[k+'M'] = new T.Mesh(c[k].mesh(), c.a < 16 ? M0 : c.a < 64 ? M2 : (c.b > c.l.b-15 ? M3 : M1)); m.name = `slabs ${c.a} ${k}`; m.userData.casc = k === 'hi' ? 7 : 6; m.matrixAutoUpdate = false; group.add(m); c[k] = null }
  // the bed: earth and moss that fills the joints and runs out to both sides
  const E = mat({name:'bed', color:true, decl:STONE, frag:REAL ? BED : `float k=n3(vP*9.)*.55+n3(vP*31.)*.45,l=n2(vP.xz*1.1+31.);vec3 e=mix(vec3(.045,.032,.020),vec3(.13,.098,.066),k);float ms=smoothstep(.46,.60,l*.62+n2(vP.xz*4.7)*.22+k*.25+vC.r*.48-.10);alb=mix(e*mix(1.45,.8,vC.g),mossC(k,n2(vP.xz*3.))*mix(vec3(1.),vec3(.42,.66,.60),vC.b),ms);float cu=n2(vP.xz*6.3+5.)*.62+n2(vP.xz*15.+9.)*.38,cv=smoothstep(.34,.60,cu);alb*=mix(1.,mix(.74,1.30,cv),vC.b);tr=alb*vec3(1.2,1.,.35)*.42*ms*vC.b;float glz=smoothstep(.05,.75,pow(sat(dot(reflect(normalize(vP-uCam),G),uSun)),4.))*vC.b,pat=smoothstep(.36,.62,n2(vP.xz*1.9+3.)*.6+n2(vP.xz*.9+17.)*.4);alb*=mix(1.,.62,glz);tr*=1.-.7*glz;alb*=mix(vec3(1.),mix(vec3(.50,.52,.55),vec3(1.06,.98,.90),pat),vC.b);ro=.95;N=bump(G,vP,(k-.5)*mix(.006,.014,ms)+(cu-.5)*.05*vC.b);ao=mix(.80,1.,vC.g)*mix(1.,mix(.62,1.,cv),vC.b);`})
  // the landing: cushions of moss that swell 15 cm over the first slabs, in patches, lower and fewer with every metre, and hardly any where the wheels touch down. Gives [height above the road, 0 between two cushions .. 1 on top]
  const mound = (t,d) => { let h = 0, c = 0; const wob = pn(t*1.6, d*1.6, 41)*.16, x = t+wob, y = d+pn(t*1.6, d*1.6, 53)*.16; for (const [q,z,o] of [[.62,1,0],[.34,.62,7]]) { const i0 = Math.floor(x/q), j0 = Math.floor(y/q); for (let i = i0-1;i <= i0+1;i++) for (let j = j0-1;j <= j0+1;j++) { const r = rng((i*7919+j*104729+o)|0), cx = (i+.15+.7*r())*q, cy = (j+.15+.7*r())*q, R0 = q*(.52+.34*r()), e = Math.hypot(x-cx, (y-cy)*1.05)/R0, near = 1-sm(.35, 2.9, cy), lane = (1-sm(.45, 1.05, Math.abs(cx)))*sm(.8, 2.2, cy); if (e >= 1 || r() > near*near*1.10+.10*near-.75*lane) continue; const v = (1-e*e)**.62, g = v*z*(.45+.55*r()); if (g > h) { h = g; c = v } } } return [h*.158*mix(.30, 1, sm(-.05, 1.0, d))*mix(.42, 1, 1-sm(1.0, 4.4, d))*(1-.55*(1-sm(.4, 1.0, Math.abs(t)))*sm(.3, 1.6, d)), c] }
  // moss grows up to the lip of the first slabs, so that nobody looks at their dark front faces: place where the stone begins at t, and its height there
  const A0 = STRETCH[1][0], lip = new Map, lipAt = t => { const k = Math.round(t*25); if (!lip.has(k)) { let s = A0; while (s < A0+2.4 && roadU(s, k/25) < -.012) s += .03; lip.set(k, s < A0+2.4 ? [s, roadU(s+.07, k/25)] : null) } return lip.get(k) }
  for (const c of C) { const first = c.a > 200 && c.a === c.l.a, B = new Buf, ds = first ? .052 : c.a < 24 ? .10 : .17, ns = Math.round((c.b-c.a)/ds), nt = first ? 128 : c.a < 24 ? 64 : 40, q = [0, 0, 0]
    for (let i = 0;i <= ns;i++) for (let j = 0;j <= nt;j++) { const s = Math.min(mix(c.a, c.b, i/ns), c.l.b-.14), ramp = sm(c.l.b-11, c.l.b-8, s), w = c.l.W(s)+mix(1.05, .30, ramp), t = (j/nt*2-1)*w, d = Math.abs(t)-(w-.75)-ramp; let u = mix(-.030, -.019, sm(60, 95, s))+(pn(t*3, s*3, 2.2)+pn(t*11, s*11, 3.2))*mix(.007, .0038, sm(60, 95, s)); u = mix(u, -.16+pn(t*2, s*2, 6)*.04, sm(.05, .75, d))
      let M = 0, V = 0; if (first) { const a = s-c.l.a, [h,v] = mound(t, a), e = sm(-.05, .55, a+.14*pn(t*2.3, 9.1)); u += .012*(1-sm(1.5, 5.0, a))*(1+1.3*pn(t*1.9, s*1.9, 7.7)); if (h > 0) { u = Math.max(u, u*.4+h+(pn(t*9, s*9, 3.3)*.010+pn(t*21, s*21, 8.3)*.005)*v); M = Math.min(1, h*16); V = v } u -= .30*(1-e); const L = lipAt(t); if (L && s < L[0]+.05) { const g = cl((s-A0)/(L[0]-A0+.03), 0, 1), b = pn(t*3.1, s*3.1, 6.1)*.030+pn(t*9, s*9, 2.1)*.010, y = mix(-.27, L[1]+.012, 1-(1-g)**1.7)+b*(.25+Math.sin(g*Math.PI)); if (y > u+.003) { const f = sm(.0, .35, g); M = Math.max(M, f); V = Math.max(V, .45+.35*f+b*6); u = y } } }
      c.l.put(s, t, u, q, 0); B.p.push(...q); B.uv.push(t, s); B.c.push(Math.max(sm(0, .4, d), first ? Math.max(M, .55*(1-sm(1.5, 6, s-c.l.a))) : 0, .55*sm(60, 95, s))*159, (first && M > 0 ? mix(.62, 1, V) : sm(-.1, .2, d))*255, first ? 255*Math.max(M, .5*(1-sm(3, 7, s-c.l.a))) : 0, 255); if (i < ns && j < nt) { const a = i*(nt+1)+j, b = a+nt+1; B.i.push(a, a+1, b+1, a, b+1, b) } B.n++ }
    c.bed = new T.Mesh(B.mesh(), E); c.bed.name = 'bed'; c.bed.userData.casc = first ? 7 : 4; c.bed.matrixAutoUpdate = false; group.add(c.bed) }
  const Mb = await rockMat(ctx, {warm:2}), sh = Array.from({length:8}, (_,i) => { const o = {pow:3.1+.35*(i%4), amp:.085, cuts:8, near:.33+.01*(i%3), far:.50}; return {hi:block(300+i, 20, o), lo:block(300+i, 5, o)} }), sw = Array.from({length:8}, (_,i) => ({hi:hewn(400+i, [.85, .42, .6], .125, {bev:.022, amp:.014, chip:.10, skip:[]}).scale(1/.85, 1/.42, 1/.6), lo:hewn(400+i, [.85, .42, .6], .40, {few:1, bev:.022, amp:.014, chip:.10, skip:[]}).scale(1/.85, 1/.42, 1/.6)})), bits = Array.from({length:5}, (_,i) => ({hi:block(450+i, 3, {pow:3.5, amp:.09, cuts:5, near:.36, far:.5})}))
  const bo = Array.from({length:4}, (_,i) => ({hi:block(470+i, 34, {pow:2.5, amp:.15, cuts:12, near:.29, far:.47}), lo:block(470+i, 9, {pow:2.5, amp:.15, cuts:12, near:.29, far:.47})})), [E1,E2,E3] = edges(), al = [new Along(bo, E3, Mb, {near:24, far:120, name:'boulder'}), new Along(sh, E1, Mb, {near:22, far:150, name:'edge'}), new Along(sw, walls(), Mb, {near:13, far:170, name:'masonry'}), new Along(bits, E2, Mb, {near:26, name:'rubble', casc:[3, 0]})]; for (const a of al) group.add(a.group)
  const see = s => { for (const a of al) a.see(s); for (const c of C) { const d = s-4, vis = c.b > d-6 && c.a < d+150, hi = vis && c.b > d-3 && c.a < d+18; c.hiM.visible = hi; c.loM.visible = vis && !hi; c.bed.visible = vis } }; see(K.S0)
  return {group, update(t,dt,r) { see(r.s) }, chunks:C}
}
