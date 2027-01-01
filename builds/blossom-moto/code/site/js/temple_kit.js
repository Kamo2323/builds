// A small box of tools that builds timber and tile geometry in code (own work). Used by temple.js.
// Everything is written into one big list per material (class Geo), already in world metres.
import * as T from 'three'
export const add = (a,b,k=1) => [a[0]+b[0]*k, a[1]+b[1]*k, a[2]+b[2]*k], sub = (a,b) => [a[0]-b[0], a[1]-b[1], a[2]-b[2]], mul = (a,k) => [a[0]*k, a[1]*k, a[2]*k]
export const dot = (a,b) => a[0]*b[0]+a[1]*b[1]+a[2]*b[2], cross = (a,b) => [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]], len = a => Math.hypot(a[0], a[1], a[2]), nrm = a => { const l = len(a)||1; return [a[0]/l, a[1]/l, a[2]/l] }
export const lerp3 = (a,b,k) => [a[0]+(b[0]-a[0])*k, a[1]+(b[1]-a[1])*k, a[2]+(b[2]-a[2])*k]
export const rng = s => () => { s |= 0; s = s+0x6D2B79F5|0; let t = Math.imul(s^s>>>15, 1|s); t = t+Math.imul(t^t>>>7, 61|t)^t; return ((t^t>>>14)>>>0)/4294967296 }
export const hs = (x,y=0) => { const s = Math.sin(x*127.1+y*311.7+4.7)*43758.5453; return s-Math.floor(s) }
export const X = [1,0,0], Y = [0,1,0], Z = [0,0,1]
const BH = [0, 0, 0], BA = [X, Y, Z]
const clamp01 = x => x < 0 ? 0 : x > 1 ? 1 : x
// the 24 corners of a bevelled box are always joined in the same way: the lists are made once, for right and left handed axes, with and without bevel
const BOXI = [0, 1].map(R => [0, 1].map(bev => {
  const I = [], q = (a,b,c,d) => I.push(a, b, c, a, c, d), t = (a,b,c) => I.push(a, b, c), id = (a,s) => a*8+s*4, g = (a,s,b,i,c,j) => id(a, s)+((a+1)%3 === b ? i*2+j : j*2+i)
  for (let a = 0;a < 3;a++) for (let s = 0;s < 2;s++) { const f = id(a, s); (s === 1) === (R === 1) ? q(f, f+2, f+3, f+1) : q(f, f+1, f+3, f+2) }
  if (bev) { for (let a = 0;a < 3;a++) { const b = (a+1)%3, c = (a+2)%3; for (let s = 0;s < 2;s++) for (let i = 0;i < 2;i++) { const p0 = g(a,s,b,i,c,0), p1 = g(a,s,b,i,c,1), q0 = g(b,i,a,s,c,0), q1 = g(b,i,a,s,c,1); (s === i) === (R === 1) ? q(p0, q0, q1, p1) : q(p0, p1, q1, q0) } }
    for (let s = 0;s < 2;s++) for (let i = 0;i < 2;i++) for (let j = 0;j < 2;j++) { const a = g(0,s,1,i,2,j), b = g(1,i,0,s,2,j), c = g(2,j,0,s,1,i); ((s+i+j)%2 === 1) === (R === 1) ? t(a, b, c) : t(a, c, b) } }
  return I }))
export class Geo {
  constructor() { this.cap = 4096; this.icap = 8192; this.p = new Float32Array(this.cap*3); this.n = new Int8Array(this.cap*4); this.u = new Float32Array(this.cap*2); this.c = new Float32Array(this.cap*4); this.z = new Uint8Array(this.cap); this.az = 0; this.i = new Uint32Array(this.icap); this.ni = 0; this.k = 0; this.frame() }
  frame(o=[0,0,0],h=0) { this.o = o; this.ch = Math.cos(h); this.sh = Math.sin(h); return this }         // following shapes are turned by heading h (0 = -z ahead, +x right) and moved to o
  room() { const G = (a,C,k) => { const b = new C(this.cap*k); b.set(a); return b }; this.cap *= 2; this.p = G(this.p, Float32Array, 3); this.n = G(this.n, Int8Array, 4); this.u = G(this.u, Float32Array, 2); this.c = G(this.c, Float32Array, 4); this.z = G(this.z, Uint8Array, 1) }
  vv(x,y,z,nx,ny,nz,u,v,c0,c1,c2,c3) { if (this.k === this.cap) this.room(); const k = this.k++, {p,n,c,ch,sh,o} = this, a = k*3, b = k*4; p[a] = o[0]+x*ch-z*sh; p[a+1] = o[1]+y; p[a+2] = o[2]+x*sh+z*ch; n[b] = (nx*ch-nz*sh)*127; n[b+1] = ny*127; n[b+2] = (nx*sh+nz*ch)*127; this.u[k*2] = u; this.u[k*2+1] = v; c[b] = c0; c[b+1] = c1; c[b+2] = c2; c[b+3] = c3; this.z[k] = this.az; return k }
  v(p,n,u,v,c) { return this.vv(p[0], p[1], p[2], n[0], n[1], n[2], u, v, c[0], c[1], c[2], c[3] ?? 1) }
  t(a,b,c) { if (this.ni+3 > this.icap) { const i = new Uint32Array(this.icap *= 2); i.set(this.i); this.i = i } const {i} = this; i[this.ni++] = a; i[this.ni++] = b; i[this.ni++] = c }
  q(a,b,c,d) { this.t(a, b, c); this.t(a, c, d) }
  // a beam: middle o, axes x y z (unit), sizes, bevel. The bevel is shaded round. colour = [seed, wear, 0, 1]; the ends get c[2] = 1 (end grain)
  box(o,x,y,z,sx,sy,sz,bev=.012,seed=.5,wear=.5,c3=1) {
    const hx = sx/2, hy = sy/2, hz = sz/2, L = hx >= hy && hx >= hz ? 0 : hy >= hz ? 1 : 2; if (this.lite) bev = 0; bev = Math.min(bev, hx*.45, hy*.45, hz*.45)
    const uo = hs(seed*91.7, 3)*7, vo = hs(seed*53.1, 9)*7, k0 = this.k, h = BH; h[0] = hx; h[1] = hy; h[2] = hz; BA[0] = x; BA[1] = y; BA[2] = z
    for (let a = 0;a < 3;a++) { const b = (a+1)%3, c = (a+2)%3, A = BA[a], Bx = BA[b], Cx = BA[c]; for (let s = 0;s < 2;s++) { const S = s*2-1, ha = S*h[a]
      for (let i = 0;i < 2;i++) for (let j = 0;j < 2;j++) { const B = (i*2-1)*(h[b]-bev), C = (j*2-1)*(h[c]-bev); let u, v; if (a === L) { u = B; v = C } else if (b === L) { v = B; u = C+ha+a } else { v = C; u = B+ha+a }
        this.vv(o[0]+A[0]*ha+Bx[0]*B+Cx[0]*C, o[1]+A[1]*ha+Bx[1]*B+Cx[1]*C, o[2]+A[2]*ha+Bx[2]*B+Cx[2]*C, A[0]*S, A[1]*S, A[2]*S, u+uo, v+vo, seed, wear, a === L && !this.noend ? 1 : 0, c3) } } }
    const R = (x[1]*y[2]-x[2]*y[1])*z[0]+(x[2]*y[0]-x[0]*y[2])*z[1]+(x[0]*y[1]-x[1]*y[0])*z[2] > 0 ? 1 : 0, T3 = BOXI[R][bev > 0 ? 1 : 0]; for (let i = 0;i < T3.length;i += 3) this.t(k0+T3[i], k0+T3[i+1], k0+T3[i+2])
  }
  // beam from point a to b; up = which way its height looks
  beam(a,b,w,h,up=Y,bev=.012,seed=.5,wear=.5,ext=0,c3=1) { const z = nrm(sub(b, a)); let x = nrm(cross(up, z)); if (!isFinite(x[0]) || Math.abs(dot(up, z)) > .999) x = nrm(cross(X, z)); const y = cross(z, x); this.box(lerp3(a, b, .5), x, y, z, w, h, len(sub(b, a))+2*ext, bev, seed, wear, c3) }
  // body of revolution around y axis dir at o: prof = [[r,y],...] from bottom to top
  lathe(o,prof,seg=16,seed=.5,wear=.5,ax=[X,Y,Z],kind=0) {
    const [x,y,z] = ax, uo = hs(seed*91.7, 3)*7, vo = hs(seed*53.1, 9)*7; let prev = null, L = 0
    for (let k = 0;k < prof.length-1;k++) { const [r0,y0] = prof[k], [r1,y1] = prof[k+1], dl = Math.hypot(r1-r0, y1-y0)||1e-6, nr = (y1-y0)/dl, ny = -(r1-r0)/dl; const a = [], b = []
      const N = (j) => { let m = [nr, ny]; if (j >= 0 && j < prof.length-1) { const [p0,q0] = prof[j], [p1,q1] = prof[j+1], e = Math.hypot(p1-p0, q1-q0)||1e-6, w = [(q1-q0)/e, -(p1-p0)/e]; if (w[0]*nr+w[1]*ny > .5) { const s = Math.hypot(m[0]+w[0], m[1]+w[1]); m = [(m[0]+w[0])/s, (m[1]+w[1])/s] } } return m }, n0 = N(k-1), n1 = N(k+1)
      for (let i = 0;i <= seg;i++) { const t = i/seg*2*Math.PI, c = Math.cos(t), s = Math.sin(t), d = add(mul(x, c), z, s); a.push(this.v(add(add(o, d, r0), y, y0), nrm(add(mul(d, n0[0]), y, n0[1])), uo+i/seg*Math.max(r0, r1)*6.28, vo+L, [seed, wear, kind, 1])); b.push(this.v(add(add(o, d, r1), y, y1), nrm(add(mul(d, n1[0]), y, n1[1])), uo+i/seg*Math.max(r0, r1)*6.28, vo+L+dl, [seed, wear, kind, 1])) }
      for (let i = 0;i < seg;i++) this.q(a[i], b[i], b[i+1], a[i+1]); L += dl }
  }
  post(o,r,h,seg=20,seed=.5,wear=.5) { this.lathe(o, [[r*.97, 0], [r, .02], [r, h*.4], [r*.96, h*.98], [r*.9, h], [0, h]], seg, seed, wear) }
  // flat shape pushed out: poly = [[x,y],...] counter clockwise, axes x,y and thickness along z
  prism(o,x,y,z,poly,d,seed=.5,wear=.5,bev=.01) {
    const n = poly.length, uo = hs(seed*91.7, 3)*7, vo = hs(seed*53.1, 9)*7, P = (p,k) => add(add(add(o, x, p[0]), y, p[1]), z, k); let cx = 0, cy = 0; for (const p of poly) { cx += p[0]/n; cy += p[1]/n }
    const inn = poly.map(p => { const l = Math.hypot(p[0]-cx, p[1]-cy)||1; return [p[0]-(p[0]-cx)/l*bev, p[1]-(p[1]-cy)/l*bev] }), hand = dot(cross(x, y), z) > 0
    const tris = T.ShapeUtils.triangulateShape(poly.map(p => new T.Vector2(...p)), [])
    for (const s of [1, -1]) { const N = mul(z, s), id = inn.map(p => this.v(P(p, s*d/2), N, p[1]+uo, p[0]+vo, [seed, wear, 0, 1])); for (const [a,b,c] of tris) (s > 0) === hand ? this.t(id[a], id[b], id[c]) : this.t(id[a], id[c], id[b]) }
    let L = 0
    for (let i = 0;i < n;i++) { const a = poly[i], b = poly[(i+1)%n], e = [b[0]-a[0], b[1]-a[1]], l = Math.hypot(...e)||1, N = nrm(add(mul(x, e[1]/l), y, -e[0]/l)), k = d/2-bev, c = [seed, wear, 0, 1], q = [[a,-k],[b,-k],[b,k],[a,k]].map(([p,w],j) => this.v(P(p, w), N, w+uo+2, L+(j === 1 || j === 2 ? l : 0)+vo, c)); hand ? this.q(...q) : this.q(q[0], q[3], q[2], q[1])
      for (const s of [1, -1]) { const ia = inn[i], ib = inn[(i+1)%n], f = [[a,s*k,N],[b,s*k,N],[ib,s*d/2,mul(z, s)],[ia,s*d/2,mul(z, s)]].map(([p,w,m]) => this.v(P(p, w), m, w+uo+2, L+vo, c)); (s > 0) === hand ? this.q(...f) : this.q(f[0], f[3], f[2], f[1]) }
      L += l }
  }
  // tiles laid one after another along a line. fr(k) = frame {o,r,n} at joint k (0 = low end). prof = [[x,y,nx,ny,(wear)],...] cross section from left to right. step = how much each tile stands over the next, lip = length share of the thick ring at its low end
  chain(fr,n,prof,{step=.01,lip=.12,seed=0,wear=.5,kind=0,jit=.006,lead=.03,skip=null}={}) {
    let A = fr(0); const m = prof.length, B0 = fr(1), tl = Math.max(.05, len(sub(B0.o, A.o))), hand = dot(cross(sub(B0.o, A.o), A.r), A.n) > 0, Q = (a,b,c,d) => hand ? this.q(a, b, c, d) : this.q(a, d, c, b)
    const fs = lip ? [-lead/tl, -lead/tl*.4, lip*.8, lip, 1] : [-lead/tl, -lead/tl*.4, 1], gs = lip ? [step*.35, step, step, step*.45, 0] : [step*.35, step, 0], vs = lip ? [0, .02, lip*tl, lip*tl+.01, tl] : [0, .02, tl], nr = fs.length, U = [0]; for (let j = 1;j < m;j++) U.push(U[j-1]+Math.hypot(prof[j][0]-prof[j-1][0], prof[j][1]-prof[j-1][1]))
    for (let k = 0;k < n;k++) {
      const B = fr(k+1); if (skip?.(k)) { A = B; continue } const sd = hs(seed+k*.37, seed*1.7+k), dx = (hs(seed+k, 5)-.5)*2*jit, dy = (hs(seed+k, 8)-.5)*jit, r = A.r, nn = A.n, k0 = this.k, a0 = A.o, wx = nn[0]*this.ch-nn[2]*this.sh, wz = nn[0]*this.sh+nn[2]*this.ch, d0 = B.o[0]-a0[0], d1 = B.o[1]-a0[1], d2 = B.o[2]-a0[2], u0 = sd*5
      this.az = Math.hypot(wx, wz) > .05 ? 1+Math.round((Math.atan2(wz, wx)/Math.PI*.5+.5)*254) : 0   // which way the slope looks: far away the shader takes the roundness out of the rows
      for (let e = 0;e < nr;e++) { const f = fs[e], g = gs[e], ox = a0[0]+d0*f, oy = a0[1]+d1*f, oz = a0[2]+d2*f, c3 = clamp01(f), vv = vs[e]+sd*3; for (let j = 0;j < m;j++) { const q = prof[j], X = q[0]+q[2]*g+dx, W = q[1]+q[3]*g+dy; this.vv(ox+r[0]*X+nn[0]*W, oy+r[1]*X+nn[1]*W, oz+r[2]*X+nn[2]*W, r[0]*q[2]+nn[0]*q[3], r[1]*q[2]+nn[1]*q[3], r[2]*q[2]+nn[2]*q[3], U[j]+u0, vv, sd, q[4] ?? wear, kind, c3) } }
      for (let e = 0;e < nr-1;e++) for (let j = 0;j < m-1;j++) { const i = k0+e*m+j; Q(i, i+m, i+m+1, i+1) }
      // the front edge of the tile
      const l = -1/(Math.hypot(d0, d1, d2) || 1), fx = d0*l, fy = d1*l, fz = d2*l, k1 = this.k; for (let j = 0;j < m;j++) { const q = prof[j], X = q[0]+q[2]*step*.35+dx, W = q[1]+q[3]*step*.35+dy, px = a0[0]+fx*lead+r[0]*X+nn[0]*W, py = a0[1]+fy*lead+r[1]*X+nn[1]*W, pz = a0[2]+fz*lead+r[2]*X+nn[2]*W, X2 = -q[2]*.03, W2 = -q[3]*.03; this.vv(px, py, pz, fx, fy, fz, .1, j*.03, sd, wear, kind, 1); this.vv(px+r[0]*X2+nn[0]*W2, py+r[1]*X2+nn[1]*W2, pz+r[2]*X2+nn[2]*W2, fx, fy, fz, .1, j*.03+.03, sd, wear, kind, 1) }
      for (let j = 0;j < m-1;j++) { const i = k1+j*2; Q(i+1, i, i+2, i+3) }
      A = B } this.az = 0
  }
  mesh(mat,{casc=7}={}) {
    const g = new T.BufferGeometry, k = this.k, c = new Uint8Array(k*4); for (let i = 0;i < c.length;i++) c[i] = clamp01(this.c[i])*255
    g.setAttribute('position', new T.BufferAttribute(this.p.slice(0, k*3), 3)); g.setAttribute('normal', new T.BufferAttribute(this.n.slice(0, k*4), 4, true)); g.setAttribute('uv', new T.BufferAttribute(this.u.slice(0, k*2), 2)); g.setAttribute('aC', new T.BufferAttribute(c, 4, true)); g.setAttribute('aZ', new T.BufferAttribute(this.z.slice(0, k), 1, true)); g.setIndex(new T.BufferAttribute(this.i.slice(0, this.ni), 1)); g.computeBoundingSphere()
    const m = new T.Mesh(g, mat); m.userData.casc = casc; this.tris = this.ni/3; this.p = this.n = this.u = this.c = this.z = this.i = null; return m
  }
}
export const arc = (r,m,a0=-Math.PI*.5,a1=Math.PI*.5,cy=0,sx=1) => Array.from({length:m+1}, (_,j) => { const a = a0+(a1-a0)*j/m; return [Math.sin(a)*r*sx, cy+Math.cos(a)*r, Math.sin(a), Math.cos(a)] })
