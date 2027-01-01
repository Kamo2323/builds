// WHAT GROWS ON THE ROCK PILLARS IN THE CLOUDS (picture 04, film 2 to 10 s). Owner: far. Most pillars are bare. Here and there an old dark pine holds on to a ledge, and two carry one real cherry tree that grows sideways out of a crack.
import * as T from 'three'
import {mat} from './core.js'
import {rng} from './flowers.js'
import {REAL} from './look.js'
const EYE = [10.6, -199.4], RAD = Math.PI/180                                             // where the lens is at film second 9
// [number of the pillar in pillars.json, what, side of the rock (degrees, 0 = towards the eye, 90 = right in the picture), metres under its head (0 = on the top), size, tilt out of the wall (rad), turn, tint or shape]
export const GROW = [
  [0,'k', 58, 30, 4.2, .15, .1, .34], [0,'pine', -30, 0, 15, .10, 0, 1], [0,'pine', 48, 0, 10, .2, 1, 0], [0,'pine', -84, 17, 11, .55, 1, 2], [0,'pine', 24, 36, 8, .6, 2, 0],
  [1,'pine', 78, 5, 12, .5, 0, 2], [1,'pine', -74, 27, 8, .6, 1, 1],
  [3,'d', 64, 32, 4.4, .25, -.2, .28], [3,'pine', -82, 8, 11, .5, 1, 0],
  [4,'pine', 20, 0, 10, .12, 2, 1],
  [8,'pine', 10, 0, 11, .1, 0, 1], [10,'pine', 75, 12, 13, .5, 1, 2], [10,'pine', 10, 0, 15, .1, 2, 0], [11,'pine', 66, 2.2, 7, .5, 0, 2],
  [15,'k', -78, 13, 3.3, .12, .1, .3], [15,'pine', 70, 11, 9, .5, 0, 2], [15,'pine', 12, 19, 7, .6, 1, 1]      // the one with the small temple roof, film 12 to 18.5 s
]
function pine(seed) {                                                                     // about 1 high: a stem that turned with the wind, a few flat torn cushions of needles
  const r = rng(seed), P = [], N = [], C = [], U = [], tri = (a,b,c,na,nb,nc,k,sh) => { P.push(...a, ...b, ...c); N.push(...na, ...nb, ...nc); for (const s of sh) C.push(k, s, r(), 1); U.push(0, 0, 0, 0, 0, 0) }
  const tube = (A,B,ra,rb) => { const d = B.map((v,i) => v-A[i]), l = Math.hypot(...d), t = d.map(v => v/l), u = Math.abs(t[1]) < .9 ? [t[2], 0, -t[0]] : [1, 0, 0], lu = Math.hypot(...u), a = u.map(v => v/lu), b = [t[1]*a[2]-t[2]*a[1], t[2]*a[0]-t[0]*a[2], t[0]*a[1]-t[1]*a[0]], n = 5; for (let i = 0;i < n;i++) { const w = [0, 1].map(k => { const q = (i+k)/n*6.2832, n_ = a.map((v,j) => v*Math.cos(q)+b[j]*Math.sin(q)); return {n:n_, p:A.map((v,j) => v+n_[j]*ra), q:B.map((v,j) => v+n_[j]*rb)} }); tri(w[0].p, w[1].p, w[1].q, w[0].n, w[1].n, w[1].n, 0, [.7, .7, .7]); tri(w[0].p, w[1].q, w[0].q, w[0].n, w[1].n, w[0].n, 0, [.7, .7, .7]) } }
  // a cushion is a dozen small tufts of needles, each a ragged star with a raised middle: its outline is torn, sky shows at the rim
  const pad = (c,w,h) => { const m = 8+Math.round(w*34), n = 10; for (let t = 0;t < m;t++) { const a = t*2.4+r()*.9, d = w*Math.sqrt((t+.3)/m)*(.85+.35*r()), up = 1-(d/w)**2, o = [c[0]+Math.cos(a)*d, c[1]+h*(.65*up-.1+.35*r()), c[2]+Math.sin(a)*d*.88], R = w*(.26+.16*r())*(.75+.4*up), a0 = r()*6, tip = [o[0], o[1]+R*.62, o[2]], li = .35+.65*Math.max(0, up*.7+.3*r()), rim = Array.from({length:n}, (_,i) => { const b = a0+i/n*6.2832, q = R*(i&1 ? .42+.2*r() : .9+.5*r()); return [o[0]+Math.cos(b)*q, o[1]-(i&1 ? -.02 : R*(.05+.4*r())), o[2]+Math.sin(b)*q] }), nn = p => { const e = [p[0]-o[0]+(o[0]-c[0])*.7, .55*R+p[1]-o[1]+.03, p[2]-o[2]+(o[2]-c[2])*.7], l = Math.hypot(...e)+1e-6; return e.map(v => v/l) }
    for (let i = 0;i < n;i++) { const k = (i+1)%n; tri(rim[i], tip, rim[k], nn(rim[i]), nn(tip), nn(rim[k]), 1, [li*.5, li, li*.5]) } } }
  const S = [[0, -.12, 0]], k = 5; let dx = .10+.10*r(), dz = (r()-.5)*.1; for (let i = 1;i <= k;i++) { const a = S[i-1]; S.push([a[0]+dx, a[1]+.19+.05*r(), a[2]+dz]); dx = -dx*(.5+.7*r())+(r()-.35)*.10; dz = (r()-.5)*.16 } for (let i = 0;i < k;i++) tube(S[i], S[i+1], .042*(1-i/k*.75), .042*(1-(i+1)/k*.75))
  const top = S[k]; pad([top[0], top[1]-.01, top[2]], .17+.04*r(), .09); let a = r()*6; for (let i = 0;i < 5;i++) { const b = S[2+Math.floor(i*.62)], f = r(), c = S[Math.min(k, 3+Math.floor(i*.62))], o = b.map((v,j) => v+(c[j]-v)*f), L = (.34-.045*i)*(.75+.5*r()); a += 2.2+.7*r(); const e = [o[0]+Math.cos(a)*L, o[1]+.03+.05*r(), o[2]+Math.sin(a)*L]; tube(o, e, .016, .008); pad(e, .15+.07*r(), .065); if (r() < .6) pad([e[0]*.55+o[0]*.45+.03, e[1]+.03, e[2]*.55+o[2]*.45], .11, .06) }
  const g = new T.BufferGeometry; g.setAttribute('position', new T.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new T.Float32BufferAttribute(N, 3)); g.setAttribute('aC', new T.Float32BufferAttribute(C, 4)); g.setAttribute('uv', new T.Float32BufferAttribute(U, 2)); return g
}
export function isleTrees(ctx) {
  const {pil,PL} = ctx.get('rock'), ray = new T.Raycaster, tmp = new T.Mesh(undefined, new T.MeshBasicMaterial({side:T.DoubleSide})), Y = new T.Vector3(0, 1, 0), geo = [pine(11), pine(23), pine(37)], put = [[], [], [], [], [], [], [], [], []], trees = [], lost = []; tmp.matrixAutoUpdate = false
  for (const [no,what,side,deep,size,tilt,turn,x] of GROW) {
    const p = PL[no]; if (!p) continue; let o = null, d = 1e9; for (const q of pil) { const e = Math.hypot(q.c.x-p[1], q.c.z-p[2]); if (e < d) { d = e; o = q } } if (!o || d > 40*p[4]) continue
    const to = Math.atan2(EYE[0]-p[1], EYE[1]-p[2])+side*RAD, out = new T.Vector3(Math.sin(to), 0, Math.cos(to)); o.x.getMatrixAt(0, tmp.matrixWorld); tmp.geometry = o.G[0]   // out points from the axis of the rock towards the wanted side
    const from = deep ? new T.Vector3(p[1], p[3]-deep*1, p[2]).addScaledVector(out, 70*p[4]) : new T.Vector3(p[1], p[3]+30, p[2]).addScaledVector(out, 3.5*p[4]); ray.set(from, deep ? out.clone().negate() : new T.Vector3(0, -1, 0)); ray.far = 200; let h; for (let k = 0;k < 6 && !h;k++) { h = ray.intersectObject(tmp, false)[0]; ray.ray.origin.y -= deep ? 4 : 0 } if (!h) { lost.push(no+what); continue }
    const at = h.point.clone().addScaledVector(out, deep ? -.02*size : 0), q = new T.Quaternion().setFromAxisAngle(Y, Math.atan2(-out.z, out.x)), q2 = new T.Quaternion().setFromAxisAngle(new T.Vector3(0, 0, 1).applyQuaternion(q), -tilt), M = new T.Matrix4().compose(at, q2.multiply(q).multiply(new T.Quaternion().setFromAxisAngle(Y, what === 'pine' ? turn : 0)), new T.Vector3(size, size, size))
    if (what === 'pine') put[x%3+(o.west ? 3 : o.tower ? 6 : 0)].push(M); else trees.push([what, M, x, o.tower])
  }
  if (lost.length) console.warn('pillar trees without ground:', lost.join(' '))
  const m = mat({name:'pines', color:true, side:T.DoubleSide, frag:`if(vC.x<.5){alb=vec3(.085,.055,.040)*(.7+.6*vC.z);ao=.8;}else{alb=mix(vec3(.016,.030,.017),vec3(.040,.058,.022),vC.y*vC.z);ao=vC.y;tr=alb*.35;${REAL ? 'float cl_=smoothstep(75.,30.,distance(vP,uCam));if(cl_>.01&&n3(vP*vec3(7.,11.,7.))*.6+n3(vP*23.)*.4<.53*cl_)discard;alb*=mix(vec3(1.),vec3(.40,.33,.50)*(.5+.9*n3(vP*5.)),cl_);tr*=mix(1.,.25,cl_);/*look b: close to the lens the far pines are dark and torn like needles*/' : ''}}ro=.9;`}), pines = new T.Group, west = new T.Group, tower = new T.Group; pines.add(west, tower)   // west: the pines of the pillars that rock.js takes away from s 333 on
  put.forEach((L,i) => { if (!L.length) return; const o = new T.InstancedMesh(geo[i%3], m, L.length); L.forEach((M,k) => o.setMatrixAt(k, M)); o.computeBoundingSphere(); o.userData.casc = 4; (i > 5 ? tower : i > 2 ? west : pines).add(o) })
  return {pines, west, tower, trees}
}
