// CHERRY BLOSSOM. Real geometry for one petal, one flower, one cluster, a twig, and a crown engine that shows any number of clusters at the right level of detail.
// Everything is made here in code, nothing is loaded. How to use it: docs/parts/trees.md
//   petalGeo(lod) one petal, flowerGeo(lod,seed) one flower facing +y, clusterGeo(lod,seed) 5 to 7 flowers on stalks around +y, origin = where it sits on the twig. Metres, real size (flower 4 cm).
//   bloomMat({...}) material for all of them (vertex colours, light through the petals). new Blossoms(ctx,{...}) a crown or a forest of crowns.
import * as T from 'three'
import {mat,U} from './core.js'
const val = v => ({value:v}), TAU = Math.PI*2, sm = (a,b,x) => { x = Math.min(1, Math.max(0, (x-a)/(b-a))); return x*x*(3-2*x) }, mix = (a,b,k) => a+(b-a)*k
export const rng = s => { let a = (s*2654435761)>>>0 || 1; return () => { a = a+0x6D2B79F5|0; let t = Math.imul(a^a>>>15, 1|a); t = t+Math.imul(t^t>>>7, 61|t)^t; return ((t^t>>>14)>>>0)/4294967296 } }
const add = (a,b,k=1) => [a[0]+b[0]*k, a[1]+b[1]*k, a[2]+b[2]*k], nrm = a => { const l = Math.hypot(...a) || 1; return [a[0]/l, a[1]/l, a[2]/l] }, crs = (a,b) => [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]]
// a right handed frame with y along d, turned by r
const frame = (d,r=0) => { const y = nrm(d), a = nrm(Math.abs(y[1]) > .9 ? crs(y, [1,0,0]) : crs(y, [0,1,0])), b = crs(a, y), c = Math.cos(r), s = Math.sin(r), x = nrm([a[0]*c+b[0]*s, a[1]*c+b[1]*s, a[2]*c+b[2]*s]); return {x, y, z:crs(x, y)} }
const put = (F,o,p) => [o[0]+F.x[0]*p[0]+F.y[0]*p[1]+F.z[0]*p[2], o[1]+F.x[1]*p[0]+F.y[1]*p[1]+F.z[1]*p[2], o[2]+F.x[2]*p[0]+F.y[2]*p[1]+F.z[2]*p[2]]
// ---- colours, linear albedo. The fourth number says what it is: 1 petal, .8 filament, .6 anther, .4 young leaf, .2 stalk and calyx
export const COL = {edge:[.94,.84,.89], mid:[.88,.60,.70], heart:[.50,.06,.14], fil:[.80,.34,.44], anther:[.74,.44,.12], leaf:[.19,.075,.030], stalk:[.13,.045,.030], calyx:[.17,.022,.035], bud:[.66,.11,.24]}
class Mesh {
  constructor() { this.p = []; this.n = []; this.u = []; this.c = []; this.i = [] }
  // a sheet: f(u,v) -> place, u 0..1 along, v -1..1 across
  sheet(nu,nv,f,col,flip=false) {
    const b = this.p.length/3, e = .02
    for (let i = 0;i <= nu;i++) for (let j = 0;j <= nv;j++) {
      const u = i/nu, v = j/nv*2-1, q = f(u, v), a = f(Math.min(1, u+e), v), a0 = f(Math.max(0, u-e), v), c = f(u, Math.min(1, v+e)), c0 = f(u, Math.max(-1, v-e)), n = nrm(crs(add(c, c0, -1), add(a, a0, -1)))
      this.p.push(...q); this.n.push(...n.map(x => flip ? -x : x)); this.u.push(v*.5+.5, u); this.c.push(...col(u, v))
    }
    for (let i = 0;i < nu;i++) for (let j = 0;j < nv;j++) { const a = b+i*(nv+1)+j, c = a+nv+1; flip ? this.i.push(a, c, a+1, a+1, c, c+1) : this.i.push(a, a+1, c, a+1, c+1, c) }
  }
  // a tube through points q with radii r, m sides
  tube(q,r,m,col) {
    const b = this.p.length/3
    q.forEach((o,i) => { const d = nrm(add(q[Math.min(i+1, q.length-1)], q[Math.max(i-1, 0)], -1)), F = frame(d); for (let k = 0;k < m;k++) { const a = k/m*TAU, e = [Math.cos(a), 0, Math.sin(a)], n = put(F, [0,0,0], e); this.p.push(...add(o, n, r[i])); this.n.push(...n); this.u.push(k/m, i/(q.length-1)); this.c.push(...col) } })
    for (let i = 0;i < q.length-1;i++) for (let k = 0;k < m;k++) { const a = b+i*m+k, c = b+i*m+(k+1)%m; this.i.push(a, a+m, c, c, a+m, c+m) }
  }
  geo() {
    const g = new T.BufferGeometry, F = (a,k) => new T.BufferAttribute(new Float32Array(a), k)
    g.setAttribute('position', F(this.p, 3)); g.setAttribute('normal', F(this.n, 3)); g.setAttribute('uv', F(this.u, 2)); g.setAttribute('aC', F(this.c, 4)); g.setIndex(this.p.length/3 > 65535 ? new T.BufferAttribute(new Uint32Array(this.i), 1) : new T.BufferAttribute(new Uint16Array(this.i), 1)); g.computeBoundingSphere(); return g
  }
}
// petal in the frame F at o: base at o, grows along F.z, upper side F.y. L = length, open = how flat it lies (0 closed .. 1 flat), tw = twist
const petal = (M,F,o,L,R,lod,open=.75,edge=0) => {
  const W = L*mix(.37, .43, R()), cup = mix(.10, .26, R()), rise = mix(.95, .16, open), wav = (R()-.5)*.10, tw = (R()-.5)*.35, no = mix(.09, .17, R()), side = (R()-.5)*.12, d = mix(.92, 1.06, R()), curl = (R()-.4)*.28
  const f = (u,v) => {
    const w = W*mix(.17, 1, sm(0, .58, u))*(1-.30*sm(.62, 1, u)), len = 1-.17*v*v-no*Math.exp(-((v/.19)**2)), a = u*len, x = v*w+side*L*a*a, r = L*(rise*(a-.38*a*a)*1.15-curl*a*a*a*.5)+cup*L*(v*v)*(.25+.75*Math.sin(Math.min(1, u)*2.6))*.62+wav*L*Math.sin(v*4.1+u*3)*u+tw*x*u*.8
    return put(F, o, [x, r, a*L*mix(.72, 1, open)])
  }
  const col = (u,v) => { const e = sm(.32, .92, u); const c = COL.mid.map((m,i) => mix(m, COL.edge[i], e)*d); return [...c, 1] }
  if (lod === 2) { // three triangles: a point at the base, the full width in the middle, a broad tip
    const b = M.p.length/3, e = .02; for (const [u,v] of [[.03,0],[.56,-1.12],[.56,1.12],[1,-.60],[1,.60]]) { const n = nrm(crs(add(f(u+e, v), f(u, v), -1), add(f(u, v+e), f(u, v), -1))); M.p.push(...f(u, v)); M.n.push(...n); M.u.push(v*.45+.5, u); M.c.push(...col(u, v)) }
    M.i.push(b, b+1, b+2, b+1, b+3, b+2, b+2, b+3, b+4); return }
  const g = lod ? 2 : 4; M.sheet(g, g, f, col, true)
}
export function petalGeo(lod=0,seed=5) { const M = new Mesh; petal(M, {x:[1,0,0], y:[0,1,0], z:[0,0,1]}, [0,0,0], .0195, rng(seed), lod, .85); return M.geo() }
const flower = (M,o,ax,R,lod,open,big=1) => {
  const roll = R()*TAU, F = frame(ax, roll), L = .0195*big*mix(.88, 1.12, R())
  for (let k = 0;k < 5;k++) { const a = k/5*TAU+(R()-.5)*.16, d = [Math.sin(a), 0, Math.cos(a)], z = put(F, [0,0,0], d), P = {y:F.y, z, x:crs(F.y, z)}; petal(M, P, add(add(o, z, .0011), F.y, (k%2)*.0004), L, R, lod, Math.min(1, open+(R()-.5)*.25)) }
  if (lod === 0) {
    const n = 15; for (let k = 0;k < n;k++) { // stamens: thin filaments that bend outwards, each with its yellow anther
      const a = k*2.39996+R(), t = mix(.08, .62, Math.sqrt((k+.5)/n))*mix(.8, 1.15, R()), l = mix(.0072, .0112, R()), dir = put(F, [0,0,0], [Math.sin(a)*Math.sin(t), Math.cos(t), Math.cos(a)*Math.sin(t)]), p1 = add(o, dir, l), s = nrm(crs(dir, F.y[0] > .9 ? [0,1,0] : [1,0,0])), w = .00019, b = M.p.length/3
      for (const [q,e] of [[o,-1],[o,1],[p1,-1],[p1,1]]) { M.p.push(...add(q, s, e*w)); M.n.push(...F.y); M.u.push(.5, .5); M.c.push(...COL.fil, .8) } M.i.push(b, b+1, b+2, b+1, b+3, b+2)
      const c = b+4, h = .00075, up = crs(dir, s); for (const q of [add(p1, s, h), add(p1, up, h), add(p1, s, -h), add(p1, up, -h), add(p1, dir, h*1.2)]) { M.p.push(...q); M.n.push(...dir); M.u.push(.5, .5); M.c.push(...COL.anther, .6) } M.i.push(c, c+1, c+4, c+1, c+2, c+4, c+2, c+3, c+4, c+3, c, c+4)
    }
    for (let k = 0;k < 5;k++) { const a = k/5*TAU+.63, z = put(F, [0,0,0], [Math.sin(a), -.35, Math.cos(a)]), X = nrm(crs(F.y, z)); M.sheet(1, 1, (u,v) => add(add(add(o, F.y, -.0006), z, u*.0062), X, v*.0011*(1-u*.9)), () => [...COL.calyx, .2], true) }
  }
}
const bud = (M,o,ax,R,lod) => { const l = mix(.0085, .0125, R()), q = [0,.35,.75,1].map(t => add(o, ax, t*l)), r = [.0018,.0042,.0036,.0005].map(x => x*mix(.9, 1.2, R())); if (lod < 2) M.tube(q, r, lod ? 3 : 6, [...COL.bud, 1]); else M.tube([q[0], q[1], q[3]], [r[0], r[1], r[3]], 3, [...COL.bud, 1]) }
const stalk = (M,a,b,mid,lod) => { if (lod === 0) M.tube([a, mid, b, add(b, nrm(add(b, mid, -1)), .0008)], [.00055, .0005, .0007, .0013], 4, [...COL.stalk, .2]); else if (lod === 1) M.tube([a, b], [.0006, .0008], 3, [...COL.stalk, .2]); else { const n = nrm(crs(add(b, a, -1), [0,1,.2])), i = M.p.length/3; for (const [q,e] of [[a,-1],[a,1],[b,0]]) { M.p.push(...add(q, n, e*.0009)); M.n.push(0, 1, 0); M.u.push(.5, .5); M.c.push(...COL.stalk, .2) } M.i.push(i, i+1, i+2) } }
const leaf = (M,o,d,R,lod) => { const F = frame([d[0]*.3, 1, d[2]*.3]), z = nrm(add(d, [0,1,0], .25)), x = nrm(crs([0,1,0], z)), y = crs(z, x), L = mix(.022, .040, R()), be = mix(.1, .5, R()), m = mix(.8, 1.5, R()); M.sheet(lod ? 2 : 5, 2, (u,v) => { const w = L*.23*Math.sin(Math.PI*Math.pow(u, .8))**.8; return add(add(add(o, z, u*L), x, v*w), y, Math.abs(v)*w*.55-be*L*u*u*.6) }, (u,v) => [...COL.leaf.map((c,i) => c*m*(i === 1 && m < 1.1 ? 1.5 : 1)), .4], true) }
export function flowerGeo(lod=0,seed=1) { const M = new Mesh; flower(M, [0,0,0], [0,1,0], rng(seed), lod, .8); return M.geo() }
const cluster = (M,o,ax,R,lod,size=1) => {
  const F = frame(ax, R()*TAU), n = 3+Math.floor(R()*2.6), P = p => put(F, o, p.map(x => x*size)), D = p => nrm(put(F, [0,0,0], p))
  for (let k = 0;k < n;k++) {
    const y = mix(.97, -.15, (k+.4)/n)+(R()-.5)*.22, a = k*2.39996+(R()-.5)*.8, s = Math.sqrt(Math.max(0, 1-y*y)), d = [Math.cos(a)*s, y, Math.sin(a)*s], l = mix(.020, .038, R()), e = [d[0]*l, d[1]*l-(1-y)*.004, d[2]*l], m = [e[0]*.45, e[1]*.45+.004, e[2]*.45]
    stalk(M, P([0,0,0]), P(e), P(m), lod); flower(M, P(e), D([d[0]+(R()-.5)*.5, d[1]+(R()-.35)*.5, d[2]+(R()-.5)*.5]), R, lod, R() < .22 ? mix(.12, .4, R()) : mix(.6, 1, R()), 1.28)
  }
  const nb = 1+Math.floor(R()*2.8); for (let k = 0;k < nb;k++) { const a = R()*TAU, y = mix(-.2, .8, R()), s = Math.sqrt(1-y*y), d = [Math.cos(a)*s, y, Math.sin(a)*s], l = mix(.02, .042, R()), e = d.map(x => x*l); stalk(M, P([0,0,0]), P(e), P(e.map(x => x*.5)), lod); bud(M, P(e), D(d), R, lod) }
  if (R() < .3) { const nl = 1+Math.floor(R()*2); for (let k = 0;k < nl;k++) { const a = R()*TAU; leaf(M, P([0,.002,0]), D([Math.cos(a), .5+R()*.6, Math.sin(a)]), R, lod) } }
}
export function clusterGeo(lod=0,seed=1) { const M = new Mesh; cluster(M, [0,0,0], [0,1,0], rng(seed), lod); return M.geo() }
// a twig of length len along +z with clusters all around it; for a branch right in front of the lens, or as a building block
export function twigGeo(lod=0,seed=1,len=.4) {
  const M = new Mesh, R = rng(seed), q = [], n = Math.max(3, Math.round(len/.05)); let a = 0, b = 0, p = [0,0,0]
  for (let i = 0;i <= n;i++) { q.push(p); a += (R()-.5)*.5; b += (R()-.45)*.35; p = add(p, nrm([Math.sin(a)*.6, Math.sin(b)*.5, 1]), len/n) }
  M.tube(q, q.map((_,i) => mix(.0042, .0016, i/n)), lod ? 3 : 6, [.10,.065,.05,.2]); for (let i = 1;i <= n;i++) for (let k = 0;k < 2;k++) { const t = R()*TAU, d = nrm([Math.cos(t), Math.sin(t)*.9+.25, i === n ? 1 : (R()-.3)*.6]); if (R() < .9) cluster(M, add(q[i], d, .002), d, R, lod, mix(.85, 1.1, R())) }
  return M.geo()
}
// ---- WIND, the same function for wood and flowers so that they stay together. q = place at rest, f = how freely it moves (0 trunk .. 1 tip of a twig). Needs uT, uWind, uBike (every material has them)
export const WIND = `
vec3 sway(vec3 q,float f){float t=uT,a=dot(q.xz,vec2(.13,.17));float g=.55+.45*sin(t*.61-a)*sin(t*.23+a*.6+1.);vec3 o=vec3(uWind.x,0.,uWind.y)*(.045*g+.020*sin(t*1.9+dot(q,vec3(.9,.5,1.1))))+vec3(.012*sin(t*2.7+q.z*2.1+q.y),.022*sin(t*1.43+dot(q.xz,vec2(.7,.6)))-.012*g,.012*sin(t*2.3+q.x*1.9));o*=uWind.z*f;
 vec3 e=q-uBike.xyz;float d2=dot(e,e),b=exp(-d2*.045)*clamp(uBike.w*.04,0.,1.)*f;o+=normalize(e+vec3(0.,.4,0.))*b*.13+b*.045*sin(t*vec3(21.,25.,19.)+q*vec3(3.1,4.3,2.7));return o;}
vec3 quiver(vec3 q,float s,float f){float t=uT*(5.+3.*s)+s*40.;vec3 e=q-uBike.xyz;float b=exp(-dot(e,e)*.045)*clamp(uBike.w*.04,0.,1.);return vec3(sin(t),sin(t*1.31+2.),cos(t*.87))*(.0022*uWind.z+.012*b)*f;}
`
const TINT = `const vec3 SHA=vec3(1.03,.86,.75);                      // the blue of the sky makes petals in the shade violet: take it out of the light that is thrown back, not out of the light that shines through
// one look for flowers and cards. c = colour of the part, k = what it is, z = tint of the cluster (0 almost white .. 1 deep pink), r = its own number
vec3 petalCol(vec3 c,float z,float r,float o){c=mix(c*vec3(.66,.37,.43),c,smoothstep(.16,.92,o));c=mix(c,sqrt(c)*vec3(.98,.94,.96),max(sat(.40-z)*.9,.42*smoothstep(.72,1.,o)));c*=mix(vec3(1.),vec3(1.,.72,.84),sat(z-.35)*1.2);return c*(.86+.18*r);}
vec3 heart(vec3 c,float u,float r){float h=1.-smoothstep(.10+.05*r,.50,u);return mix(c,vec3(.47,.040,.105),h*h*.30+.66*(1.-smoothstep(.12,.34,u)));}
vec3 through(vec3 c){return c*vec3(1.0,.84,1.02)*uThr;}
`
const FRAG = `float k=vC.a;vec3 c=vC.rgb;ro=.62;
if(k>.9){c=petalCol(heart(c,vU.y,fract(vI.x*61.7)),vI.z,fract(vI.x*37.3),vI.y);float ve=abs(fract(vU.x*9.+.25*sin(vU.y*5.))-.5);c*=1.-.07*smoothstep(.16,.0,ve)*smoothstep(.15,.5,vU.y);alb=c*SHA;tr=through(c);ro=.52;}
else if(k>.7){alb=c;tr=c*.5;}else if(k>.5){alb=c;}else if(k>.3){alb=c;tr=c*vec3(2.6,1.5,.7);ro=.38;}else{alb=c;ro=.6;}
ao=vI.y;`
export const bloomMat = ({thr=.62,frag='',vert='',wvert='',vdecl='',...o}={}) => mat({color:true, side:T.DoubleSide, decl:'uniform float uThr;'+TINT, uni:{uThr:val(thr), ...(o.uni || {})}, frag:FRAG+frag, vdecl:WIND+vdecl, vert, wvert, name:'bloom', ...(o.defs ? {defs:o.defs} : {}), ...(o.shroud ? {shroud:o.shroud} : {})})
// ---- PICTURES of the real clusters, drawn once while loading: 4 x 4 clusters seen from different sides. tCa = colour * cover, cover. tCn = normal xy, how much light goes through, occlusion
let CARD = null
export function cards(R) {
  if (CARD) return CARD
  const N = 1024, t = new T.WebGLRenderTarget(N, N, {count:2, samples:4, type:T.HalfFloatType, generateMipmaps:true, minFilter:T.LinearMipmapLinearFilter, magFilter:T.LinearFilter, anisotropy:1}), s = new T.Scene, c = new T.OrthographicCamera(-2, 2, 2, -2, .01, 10); c.position.z = 5
  const m = new T.ShaderMaterial({glslVersion:T.GLSL3, side:T.DoubleSide, vertexShader:'in vec4 aC;out vec4 c;out vec3 n;out float h;out float u;void main(){u=uv.y;c=aC;n=mat3(modelViewMatrix)*normal;h=length(position);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
    fragmentShader:'precision highp float;in vec4 c;in vec3 n;in float h;in float u;layout(location=0) out vec4 o0;layout(location=1) out vec4 o1;void main(){vec3 N=normalize(n)*(gl_FrontFacing?1.:-1.);float a=mix(.45,1.,smoothstep(.012,.046,h));vec3 k=c.rgb;if(c.a>.9){float q=1.-smoothstep(.12,.50,u);k=mix(k,vec3(.47,.040,.105),q*q*.30+.66*(1.-smoothstep(.12,.34,u)));}o0=vec4(k,1.);o1=vec4(N.xy*.5+.5,c.a>.9?1.:c.a>.7?.6:c.a>.35&&c.a<.5?.5:0.,a);}'})
  const q = rng(77); for (let i = 0;i < 16;i++) { const g = clusterGeo(0, 11+i%7), o = new T.Mesh(g, m), k = i < 12 ? 1 : 0, a = (k ? .75 : 1.35)*Math.sqrt(q()); o.rotation.set(Math.PI/2-a*Math.cos(i*2.4), q()*TAU, a*Math.sin(i*2.4), 'XYZ'); o.scale.setScalar(CK); o.position.set(i%4-1.5, Math.floor(i/4)-1.5, 0); s.add(o) }
  const was = [R.getRenderTarget(), R.autoClear, R.getClearColor(new T.Color), R.getClearAlpha()]; R.setRenderTarget(t); R.setClearColor(0, 0); R.clear(); R.render(s, c); R.setRenderTarget(was[0]); R.setClearColor(was[2], was[3]); R.autoClear = was[1]; for (const o of s.children) o.geometry.dispose()
  return CARD = {c:t.textures[0], n:t.textures[1], target:t}
}
const CK = 1/.135                                                   // a card shows a square of 13.5 cm
// ---- A CROWN OF CLUSTERS. data = Float32Array, 12 numbers per cluster, all in world metres:
//   0..2 place on the twig, 3 size (1 = 10 cm wide), 4..6 the way it points, 7 turn (rad), 8 leave 0 (is filled with its rank), 9 share of the sky it sees 0..1, 10 tint 0 pale .. 1 deep pink, 11 how freely it moves 0..1
// groups = [{data, n?}] : one per tree or per big limb (6 to 12 m wide is best), sorted out as a whole when out of the picture. Clusters inside a group must be in random order (shuffle(data) does it).
export function shuffle(d,seed=3) { const R = rng(seed), n = d.length/12, t = new Float32Array(12); for (let i = n-1;i > 0;i--) { const j = Math.floor(R()*(i+1)); t.set(d.subarray(i*12, i*12+12)); d.copyWithin(i*12, j*12, j*12+12); d.set(t, j*12) } return d }
const ATT = (g,b) => { g.setAttribute('aP', new T.InterleavedBufferAttribute(b, 4, 0)); g.setAttribute('aD', new T.InterleavedBufferAttribute(b, 4, 4)); g.setAttribute('aI', new T.InterleavedBufferAttribute(b, 4, 8)) }
const HEAD = 'in vec4 aP,aD;uniform vec4 uL;uniform vec3 uSunJ;'
export class Blossoms {
  // near: [m] borders between the four levels: full flowers | simple flowers | flowers of 10 triangles | pictures. thin: from this distance on fewer and larger pictures. shade: share of clusters that throw shadow
  constructor(ctx,{groups=[],near=[2.8,5.5,9.5],thin=26,least=.03,shade=.42,thr=.62,shroud=null,bounce=0}={}) {
    this.ctx = ctx; this.near = near; this.thin = thin; this.least = least; this.group = new T.Group; this.groups = []; this.last = new T.Vector3(1e9, 0, 0); const V = this.V = 3, C = cards(ctx.R)
    const vert = `vI=aI;vec3 y=aD.xyz,xa=normalize(abs(y.y)>.9?cross(y,vec3(1.,0.,0.)):cross(y,vec3(0.,1.,0.))),zb=cross(xa,y);float cr=cos(aD.w),sr=sin(aD.w);vec3 X=xa*cr+zb*sr,Z=cross(X,y);float ds=distance(aP.xyz,uCam)*(.88+.24*fract(aI.x*91.7));bool on=ds>=uL.x&&ds<uL.y;
#ifdef DEPTH
if(fract(aI.x*53.1)>uL.z)on=false;
#endif
vI.y*=mix(.50,1.,smoothstep(.012,.046,length(p)));p=on?(X*p.x+y*p.y+Z*p.z)*aP.w+aP.xyz:aP.xyz;n=X*n.x+y*n.y+Z*n.z;`
    this.pools = [0,1,2].map(l => { const m = bloomMat({thr, vdecl:HEAD, vert, wvert:'{vec3 dw=sway(aP.xyz,aI.w)+quiver(aP.xyz,fract(aI.x*17.),1.);w+=dw;wp+=dw;}', uni:{uL:val(new T.Vector4(l ? near[l-1] : 0, near[l], shade, 0))}, shroud}); return Array.from({length:V}, (_,v) => { const b = clusterGeo(l, 11+v*2), g = new T.InstancedBufferGeometry; for (const k of ['position','normal','uv','aC']) g.setAttribute(k, b.attributes[k]); g.setIndex(b.index); const o = new T.Mesh(g, m); o.frustumCulled = false; o.userData.noShadow = true; this.group.add(o); const p = {o, g, n:0, cap:0, buf:null, tri:b.index.count/3}; this.grow(p, [256,1024,4096][l]); return p }) })
    // cards that always face the eye (in the shadow maps: the sun)
    const q = this.quad = new T.BufferGeometry; q.setAttribute('position', new T.BufferAttribute(new Float32Array([-1,-1,0,1,-1,0,1,1,0,-1,1,0]), 3)); q.setAttribute('normal', new T.BufferAttribute(new Float32Array(12).fill(0).map((_,i) => i%3 === 2 ? 1 : 0), 3)); q.setAttribute('uv', new T.BufferAttribute(new Float32Array([0,0,1,0,1,1,0,1]), 2)); q.setIndex([0,1,2,0,2,3])
    this.cm = mat({name:'blossom cards', side:T.DoubleSide, shroud, uni:{uL:val(new T.Vector4(near[2], thin, shade, least)), tCa:val(C.c), tCn:val(C.n), uThr:val(thr)}, decl:'uniform sampler2D tCa,tCn;uniform float uThr;in vec3 vR,vF;'+TINT, vdecl:WIND+HEAD+'out vec3 vR,vF;',
      vert:`vI=aI;vec3 F=uCam-aP.xyz;float dc=length(F);F/=dc;float ds=dc*(.88+.24*fract(aI.x*91.7));bool on=ds>=uL.x;float kp=clamp(pow(uL.y/max(dc,1.),1.35),uL.w,1.),sz=aP.w*inversesqrt(kp)*smoothstep(0.,.12,(kp*1.12-aI.x)/kp);
#ifdef DEPTH
F=uSunJ;on=fract(aI.x*53.1)<=uL.z;                                      // in the shadow maps pictures stand in for all levels
#endif
if(sz<=0.)on=false;float ci=floor(fract(aI.x*29.3)*16.),ro=aD.w,co=cos(ro),so=sin(ro);vec3 R0=normalize(cross(vec3(0.,1.,0.),F)),U0=cross(F,R0),Rr=R0*co+U0*so,Ur=U0*co-R0*so;vR=Rr;vF=F;vU=(vec2(mod(ci,4.),floor(ci/4.))+uv)*.25;
vec3 ce=aP.xyz+aD.xyz*aP.w*.022;p=on?ce+(Rr*p.x+Ur*p.y)*sz*.0675:ce;n=F;`, wvert:'{vec3 dw=sway(aP.xyz,aI.w);w+=dw;wp+=dw;}',
      frag:`vec4 q=texture(tCa,vU,-1.3);if(q.a<.30+.36*ign(gl_FragCoord.xy+vI.x*977.))discard;vec4 m=texture(tCn,vU,-1.3);vec3 c=q.rgb/q.a;m/=q.a;vec2 e=clamp(m.xy*2.-1.,-1.,1.);vec3 Fw=normalize(vF),Rw=normalize(vR),Uw=cross(Fw,Rw);N=normalize(Rw*e.x+Uw*e.y+Fw*sqrt(max(.05,1.-dot(e,e))));G=N;c=petalCol(c,vI.z,fract(vI.x*37.3),vI.y);alb=c*SHA;tr=through(c)*sat(m.z);ro=.6;ao=vI.y*sat(m.w);`})
    for (const g of groups) this.add(g.data)
  }
  grow(p,cap) { p.cap = cap; p.buf = new T.InstancedInterleavedBuffer(new Float32Array(cap*12), 12, 1); p.buf.setUsage(T.DynamicDrawUsage); ATT(p.g, p.buf); delete p.g._maxInstanceCount   /* three.js keeps the size of the first buffer otherwise and draws no more than that */
    }
  add(data) {
    const n = data.length/12; if (!n) return; let a = [1e9,1e9,1e9], b = [-1e9,-1e9,-1e9]; for (let i = 0;i < n;i++) { data[i*12+8] = (i+.5)/n; for (let k = 0;k < 3;k++) { const v = data[i*12+k]; if (v < a[k]) a[k] = v; if (v > b[k]) b[k] = v } }
    const c = new T.Vector3((a[0]+b[0])/2, (a[1]+b[1])/2, (a[2]+b[2])/2); let r = 0; for (let i = 0;i < n;i++) r = Math.max(r, Math.hypot(data[i*12]-c.x, data[i*12+1]-c.y, data[i*12+2]-c.z))
    const g = new T.InstancedBufferGeometry; for (const k of ['position','normal','uv']) g.setAttribute(k, this.quad.attributes[k]); g.setIndex(this.quad.index); ATT(g, new T.InstancedInterleavedBuffer(data, 12, 1)); g.instanceCount = n; g.boundingSphere = new T.Sphere(c, r+.4)
    const o = new T.Mesh(g, this.cm); this.group.add(o); const G = {data, n, c, r, o, on:true}; this.groups.push(G); this.last.set(1e9, 0, 0); return G
  }
  // call every step with the camera's place
  update(cam) {
    const c = cam.position || cam, [r0,r1,r2] = this.near; if (this.last.distanceToSquared(c) < .16) return; this.last.copy(c)
    for (const P of this.pools) for (const p of P) p.n = 0
    const E = .5
    for (const G of this.groups) {
      G.o.visible = G.on; if (!G.on) continue; const d = c.distanceTo(G.c)-G.r, k = Math.min(1, Math.max(this.least, (this.thin/Math.max(1, d-1))**1.35)); G.o.geometry.instanceCount = Math.min(G.n, Math.ceil(G.n*k*1.12)+1)
      if (d > r2*1.14+E) continue; const D = G.data
      for (let i = 0;i < G.n;i++) { const o = i*12, x = D[o]-c.x, y = D[o+1]-c.y, z = D[o+2]-c.z, e = D[o+8]*91.7, ds = Math.sqrt(x*x+y*y+z*z)*(.88+.24*(e-Math.floor(e))); if (ds > r2+E) continue; const v = i%this.V; if (ds < r0+E) this.put(this.pools[0][v], D, o); if (ds > r0-E && ds < r1+E) this.put(this.pools[1][v], D, o); if (ds > r1-E) this.put(this.pools[2][v], D, o) }
    }
    for (const P of this.pools) for (const p of P) { p.o.visible = p.n > 0; p.g.instanceCount = p.n; if (p.n) { p.buf.clearUpdateRanges(); p.buf.addUpdateRange(0, p.n*12); p.buf.needsUpdate = true } }
  }
  put(p,D,o) { if (p.n >= p.cap) { const old = p.buf.array; this.grow(p, p.cap*2); p.buf.array.set(old) } const a = p.buf.array, q = p.n++*12; for (let k = 0;k < 12;k++) a[q+k] = D[o+k] }
  stats() { return {clusters:this.groups.reduce((a,g) => a+g.n, 0), full:this.pools[0].reduce((a,p) => a+p.n, 0), simple:this.pools[1].reduce((a,p) => a+p.n, 0), small:this.pools[2].reduce((a,p) => a+p.n, 0), tris:this.pools.flat().reduce((a,p) => a+p.n*p.tri, 0)} }
}
// test page: ?m=flowers shows a petal, a flower, a cluster and a twig near the start (only when asked for by name)
export async function build(ctx) {
  if (!ctx.Q.has('flowertest')) return {}
  const g = new T.Group, K = ctx.K, o = K.at(14), put1 = (G,x,y,z,r=0) => { const q = new T.Mesh(G, bloomMat({})); q.position.set(o.x+x, o.y+y, o.z+z); q.rotation.y = r; q.rotation.x = .5; g.add(q) }
  put1(petalGeo(0), -.10, 1, 0); put1(flowerGeo(0), -.045, 1, 0); put1(clusterGeo(0, 11), .03, .98, 0); put1(clusterGeo(1, 11), .13, .98, 0); put1(clusterGeo(2, 11), .23, .98, 0)
  put1(twigGeo(0, 3, .35), -.05, 1.13, 0, 1.3); return {group:g}
}
