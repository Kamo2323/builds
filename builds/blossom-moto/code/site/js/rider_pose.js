// THE RIDER'S BONES. Pure maths, runs in the game and in node (tools/rider/poses.mjs makes the poses for the cloth simulation with exactly this code).
// Ideas for the two-bone arms and legs and for the exact springs come from rider.js of "Down the Wall" (MIT), rewritten for another skeleton.
// Space: the bike's own (origin on the ground midway between the wheels, -z forward, +x right). Every bone has a rest point and a turn away from the rest pose.
import * as T from 'three'
const {PI,sin,cos,abs,min,max,exp,sqrt,acos,atan2} = Math
export const RAD = PI/180, cl = (x,a,b) => x < a ? a : x > b ? b : x, mix = (a,b,k) => a+(b-a)*k, ss = (a,b,x) => { x = cl((x-a)/(b-a), 0, 1); return x*x*(3-2*x) }
export const V = (x=0,y=0,z=0) => new T.Vector3(x,y,z), Q = () => new T.Quaternion
const X = V(1,0,0), Y = V(0,1,0), Z = V(0,0,1)
// spring with an exact step: w = speed (rad/s), z = damping (1 = no overshoot)
export class Sp {
  constructor(x=0) { this.x = x; this.v = 0 }
  to(t,w,dt,z=1) {
    const e = this.x-t
    if (z >= 1) { const a = (this.v+w*e)*dt, k = exp(-w*dt); this.v = (this.v-w*a)*k; return this.x = t+(e+a)*k }
    const d = w*sqrt(1-z*z), k = exp(-z*w*dt), c = cos(d*dt), s = sin(d*dt), b = (this.v+z*w*e)/d
    this.x = t+k*(e*c+b*s); this.v = k*(this.v*c-(z*w*b+d*e)*s); return this.x
  }
  set(x) { this.x = x; this.v = 0; return x }
}
// turn: pitch forward, roll to the right, yaw to the left (degrees)
export const eul = (p,r,y) => Q().setFromAxisAngle(Y, y*RAD).multiply(Q().setFromAxisAngle(Z, -r*RAD)).multiply(Q().setFromAxisAngle(X, -p*RAD))
// turn that brings the pair of directions (a = main, b = second) onto (c, d)
const basis = (a,b) => { const y = a.clone().normalize(), x = b.clone().addScaledVector(y, -b.dot(y)).normalize(), z = V().crossVectors(x, y); return Q().setFromRotationMatrix(new T.Matrix4().makeBasis(x, y, z)) }
const align = (a,b,c,d) => basis(c, d).multiply(basis(a, b).invert())
const twist = (q,ax) => { const k = q.x*ax.x+q.y*ax.y+q.z*ax.z; let a = 2*atan2(k, q.w); if (a > PI) a -= 2*PI; if (a < -PI) a += 2*PI; return a }
export const SD = ['L','R'], sg = {L:-1,R:1}
export class Body {
  constructor(j) {
    this.names = j.names; this.n = j.names.length; this.ix = Object.fromEntries(j.names.map((n,i) => [n, i])); this.O = j.O.map(a => V(...a)); const t = this.tips = {}; for (const k in j.tips) t[k] = V(...j.tips[k])
    this.P = this.O.map(o => o.clone()); this.D = this.O.map(() => Q()); this.M = new Float32Array(this.n*12)      // place and turn of every bone now; M = 3 rows of a 3x4 matrix that moves rest points
    const o = n => this.O[this.ix[n]]; this.L = {ua:o('uarmL').distanceTo(o('farmL')), fa:o('farmL').distanceTo(o('handL')), th:o('thighL').distanceTo(o('shinL')), sh:o('shinL').distanceTo(o('footL'))}
    this.r = {}; for (const s of SD) { const m = sg[s], u = o('farm'+s).clone().sub(o('uarm'+s)).normalize(), f = o('hand'+s).clone().sub(o('farm'+s)).normalize(), th = o('shin'+s).clone().sub(o('thigh'+s)).normalize(), sh = o('foot'+s).clone().sub(o('shin'+s)).normalize()
      this.r[s] = {u, f, eh:V().crossVectors(u, f).normalize(), th, sh, kh:X.clone(), hd:t['knu'+s].clone().sub(o('hand'+s)).normalize(), ha:V(t.pkyL.x-t.idxL.x, t.pkyL.y-t.idxL.y, t.pkyL.z-t.idxL.z).normalize()}; if (m > 0) this.r[s].ha.x *= -1; this.r[s].ha.multiplyScalar(-m*-1) }
    // ha: along the bar, always pointing to his right: left hand little finger -> index, right hand index -> little finger
    this.r.L.ha.copy(t.idxL).sub(t.pkyL).normalize(); this.r.R.ha.copy(this.r.L.ha); this.r.R.ha.y *= -1; this.r.R.ha.z *= -1
    this.ang = {}
  }
  at(n) { return this.P[this.ix[n]] }
  // where a rest point goes with bone n
  mv(n,p) { const i = this.ix[n]; return p.clone().sub(this.O[i]).applyQuaternion(this.D[i]).add(this.P[i]) }
  // p: hip [x,y,z], pel [pitch,roll,yaw], sp [[p,r,y] x3], head (turn, in bike space) , neck share, hand {L,R}: {o: wrist place, q: turn of the hand bone}, foot same (ankle), ep / kp: poles of elbows and knees, shr: shoulders pulled up
  solve(p) {
    const {ix,O,P,D,L} = this, set = (n,pos,q) => { const i = ix[n]; P[i].copy(pos); D[i].copy(q) }, rel = (n,b) => O[ix[n]].clone().sub(O[ix[b]]).applyQuaternion(D[ix[b]]).add(P[ix[b]])
    const qh = eul(...p.pel), off = V(), ch = ['spine1','spine2','chest']; let qc
    const torso = () => { let q = qh; set('hips', V(...p.hip).add(off), qh); ch.forEach((n,i) => { const at = rel(n, i ? ch[i-1] : 'hips'); q = q.clone().multiply(eul(...p.sp[i])); set(n, at, q) }); qc = q }
    // collar bone follows the arm a little: up and forward
    const collar = s => { const m = sg[s], H = p.hand[s], c0 = rel('clav'+s, 'chest'), sh0 = O[ix['uarm'+s]].clone().sub(O[ix['clav'+s]]).applyQuaternion(qc).add(c0), d = H.o.clone().sub(sh0).applyQuaternion(qc.clone().invert()), up = mix(-3, 16, ss(-.45, .35, d.y))+(p.shr || 0), fw = mix(-8, 26, ss(-.1, .5, -d.z)), qcl = qc.clone().multiply(Q().setFromAxisAngle(Y, m*fw*RAD)).multiply(Q().setFromAxisAngle(Z, m*up*RAD)); set('clav'+s, c0, qcl); return qcl }
    // hands stay on the grips and feet on the pegs: when an arm or a leg would be too short, the whole body comes closer
    // The pull sets in softly before a limb is straight, otherwise elbows and knees jump there
    for (let it = 0;it < 10;it++) { torso(); let far = 0; for (const s of SD) { collar(s); const f = (a,b,l,w) => { const v = b.clone().sub(a), x = (v.length()-l)/w; if (x > -5) { far = 1; off.addScaledVector(v.normalize(), w*Math.log(1+exp(min(x, 30)))*.5) } }; f(rel('uarm'+s, 'clav'+s), p.hand[s].o, (L.ua+L.fa)*.974, .010); f(rel('thigh'+s, 'hips'), p.foot[s].o, (L.th+L.sh)*.994, .0030) } if (!far) break }
    this.off = off
    const qd = p.head; { const a = Q().slerpQuaternions(qc, qd, .5); set('neck', rel('neck', 'chest'), a); set('head', rel('head', 'neck'), qd) }
    for (const s of SD) {
      const m = sg[s], r = this.r[s], H = p.hand[s], qcl = collar(s)
      const a = rel('uarm'+s, 'clav'+s), e = this.ik(a, H.o, L.ua, L.fa, p.ep[s]), u = e.p.clone().sub(a).normalize(), f = e.b.clone().sub(e.p).normalize()
      const qU = align(r.u, r.eh, u, V().crossVectors(u, f)), qF = align(r.f, r.eh, f, V().crossVectors(u, f))
      const sw = Q().setFromUnitVectors(r.u.clone().applyQuaternion(qcl), u).multiply(qcl), tw = twist(sw.clone().invert().multiply(qU), r.u)      // upper arm: the shoulder end turns only a part of the way
      set('uarm'+s, a, sw.clone().multiply(Q().setFromAxisAngle(r.u, tw*.3))); set('uarmT'+s, rel('uarmT'+s, 'uarm'+s), sw.clone().multiply(Q().setFromAxisAngle(r.u, tw*.85))); set('farm'+s, e.p, qF)
      const hs = Q().setFromUnitVectors(r.f.clone().applyQuaternion(H.q), f).multiply(H.q), t2 = twist(qF.clone().invert().multiply(hs), r.f)
      set('farmT'+s, rel('farmT'+s, 'farm'+s), qF.clone().multiply(Q().setFromAxisAngle(r.f, t2*.6))); set('hand'+s, e.b, H.q); this.ang['e'+s] = acos(cl(u.dot(f), -1, 1)); this.ang['tw'+s] = tw; this.ang['tf'+s] = t2
      const h = rel('thigh'+s, 'hips'), Fo = p.foot[s], k = this.ik(h, Fo.o, L.th, L.sh, p.kp[s]), t = k.p.clone().sub(h).normalize(), l = k.b.clone().sub(k.p).normalize(), n = V().crossVectors(l, t).multiplyScalar(1)
      if (n.lengthSq() < 1e-6) n.copy(X); const qT = align(r.th, r.kh, t, n), qS = align(r.sh, r.kh, l, n), st = Q().setFromUnitVectors(r.th.clone().applyQuaternion(qh), t).multiply(qh), t3 = twist(st.clone().invert().multiply(qT), r.th)
      set('thigh'+s, h, st.clone().multiply(Q().setFromAxisAngle(r.th, t3*.3))); set('thighT'+s, rel('thighT'+s, 'thigh'+s), st.clone().multiply(Q().setFromAxisAngle(r.th, t3*.85))); set('shin'+s, k.p, qS); set('foot'+s, k.b, Fo.q); this.ang['k'+s] = acos(cl(t.dot(l), -1, 1))
    }
    return this.mats()
  }
  ik(a,b,l1,l2,pole) { const d = b.clone().sub(a), L = min(d.length(), (l1+l2)*.9985); d.normalize(); const x = (l1*l1-l2*l2+L*L)/(2*L), r = sqrt(max(0, l1*l1-x*x)), e = pole.clone().addScaledVector(d, -pole.dot(d)).normalize(); return {p:a.clone().addScaledVector(d, x).addScaledVector(e, r), b:a.clone().addScaledVector(d, L)} }
  mats() {
    const {P,D,O,M} = this; for (let i = 0;i < this.n;i++) { const {x,y,z,w} = D[i], o = O[i], p = P[i], a = 1-2*(y*y+z*z), b = 2*(x*y-z*w), c = 2*(x*z+y*w), d = 2*(x*y+z*w), e = 1-2*(x*x+z*z), f = 2*(y*z-x*w), g = 2*(x*z-y*w), h = 2*(y*z+x*w), k = 1-2*(x*x+y*y); M.set([a,b,c,p.x-a*o.x-b*o.y-c*o.z, d,e,f,p.y-d*o.x-e*o.y-f*o.z, g,h,k,p.z-g*o.x-h*o.y-k*o.z], i*12) } return M
  }
  // hand on a grip: g = {o,q} middle of the grip and turn of the bar there (bar along x), a = how far the hand is turned round the bar (rad, + = wrist up)
  grip(s,g,a) { const q = g.q.clone().multiply(Q().setFromAxisAngle(X, a)), r = this.r[s], hq = q.clone().multiply(align(r.hd, r.ha, V(0, -.30, -.954), X)); return {o:V(sg[s]*.004, .050, .088).applyQuaternion(q).add(g.o), q:hq, gq:q} }
  // foot on a peg: peg place, toe out and toe down in degrees
  peg(s,o,out,down,roll=0) { const m = sg[s], q = Q().setFromAxisAngle(Y, (-m*(out-0))*RAD).multiply(Q().setFromAxisAngle(X, -down*RAD)).multiply(Q().setFromAxisAngle(Z, m*roll*RAD)), k = this.O[this.ix['foot'+s]], c = V(k.x-m*.0, -.030, k.z-.105); return {o:k.clone().sub(c).applyQuaternion(q).add(o), q} }
}
// ---- poses. hip: place of the pelvis in the bike's space; pel, sp: pitch, roll, yaw in degrees (pitch adds up along the spine); head: absolute turn; el: elbow poles (out, up, back); kn: knee poles (out, up, back)
export const KEYS = {
  stand:  {hip:[.105,1.245,.345], pel:[32,-4,-5], sp:[[3,1,0],[6,2,0],[5,2,0]], head:[15,0,-22], el:[1,-.80,.06], kn:[.55,0,-1], ft:[10,3]},
  attack: {hip:[0,1.100,.505], pel:[38,0,0], sp:[[3,0,0],[6,0,0],[5,0,0]], head:[12,0,0], el:[.80,-.60,.18], kn:[.32,0,-1], ft:[10,2]},
  crouch: {hip:[0,1.035,.535], pel:[41,0,0], sp:[[4,0,0],[8,0,0],[6,0,0]], head:[8,0,0], el:[.80,-.60,.18], kn:[.20,0,-1], ft:[12,0]},
  reach:  {hip:[0,1.08,.59], pel:[46,0,0], sp:[[3,0,0],[5,0,0],[3,0,0]], head:[10,0,0], el:[.72,-.64,.20], kn:[.36,0,-1], ft:[10,4]},
  whipR:  {hip:[-.11,.985,.40], pel:[21,8,26], sp:[[4,4,5],[6,5,7],[5,2,5]], head:[8,4,42], el:[.66,-.64,.20], kn:[.46,0,-1], ft:[10,4]},
  whipL:  {hip:[.11,.985,.40], pel:[21,-8,-26], sp:[[4,-4,-5],[6,-5,-7],[5,-2,-5]], head:[8,-4,-42], el:[.66,-.64,.20], kn:[.46,0,-1], ft:[10,4]},
  // these have no cloth of their own (the folds come from the nearest ones above)
  low:    {hip:[0,.945,.575], pel:[43,0,0], sp:[[4,0,0],[8,0,0],[6,0,0]], head:[4,0,0], el:[.78,-.52,.16], kn:[.52,0,-1], ft:[12,-4]},
  tall:   {hip:[0,1.235,.400], pel:[30,0,0], sp:[[2,0,0],[3,0,0],[2,0,0]], head:[10,0,0], el:[.70,-.62,.20], kn:[.26,0,-1], ft:[10,12]},
  land:   {hip:[0,1.195,.540], pel:[41,0,0], sp:[[2,0,0],[3,0,0],[1,0,0]], head:[10,0,0], el:[.74,-.60,.18], kn:[.34,0,-1], ft:[10,10]},
  pull:   {hip:[0,1.120,.640], pel:[27,0,0], sp:[[-1,0,0],[-4,0,0],[-8,0,0]], head:[-10,0,0], el:[.62,-.60,.24], kn:[.30,0,-1], ft:[10,14]},
  end:    {hip:[0,1.030,.695], pel:[39,0,0], sp:[[0,0,0],[-2,0,0],[-4,0,0]], head:[-10,0,0], el:[.80,-.52,.24], kn:[.30,0,-1], ft:[12,20]},
  flip:   {hip:[0,.93,.50], pel:[6,0,0], sp:[[4,0,0],[4,0,0],[-4,0,0]], head:[-38,0,0], el:[.8,-.35,.3], kn:[.34,0,-1], ft:[10,8]},
}
export const HANDLES = {grips:[{o:V(-.397,1.09,-.23), q:eul(0,0,-11.5)}, {o:V(.397,1.09,-.23), q:eul(0,0,11.5)}], pegs:[V(-.213,.251,.109), V(.213,.251,.109)]}   // where the bike has them when it stands with the rider on it
export const lerpKey = (a,b,k) => { const L = (x,y) => Array.isArray(x) ? x.map((v,i) => L(v, y[i])) : mix(x, y, k), o = {}; for (const n in a) o[n] = L(a[n], b[n]); return o }
export function params(B,k,H=HANDLES) {
  const p = {hip:k.hip, pel:k.pel, sp:k.sp, shr:k.shr || 0, head:k.hq || eul(...k.head), hand:{}, foot:{}, ep:{}, kp:{}}
  SD.forEach((s,i) => {
    const m = sg[s], g = H.grips[i], e = k['el'+s] || k.el, n = k['kn'+s] || k.kn; p.ep[s] = V(m*e[0], e[1], e[2]); p.kp[s] = V(m*n[0], n[1], n[2])
    p.foot[s] = B.peg(s, H.pegs[i], k.ft[0], k.ft[1]); const f = k['fo'+s]      // a foot off the peg: f = [share, out, up, back, toe out, toe down], metres from the peg
    if (f && f[0] > 1e-4) { const w = ss(0, 1, f[0]), o = H.pegs[i].clone().add(V(m*(f[1]*w+.09*4*w*(1-w)), f[2]*w+.03*4*w*(1-w), f[3]*w)), b = B.peg(s, o, mix(k.ft[0], f[4], w), mix(k.ft[1], f[5], w)); p.foot[s] = b } p.hand[s] = B.grip(s, g, -.2)
  })
  // hands turn round the bar until they are in line with the forearm
  for (let it = 0;it < 2;it++) { B.solve(p); SD.forEach((s,i) => { const f = B.at('hand'+s).clone().sub(B.at('farm'+s)).normalize().applyQuaternion(H.grips[i].q.clone().invert()), sl = atan2(-f.y, max(.15, -f.z)); p.hand[s] = B.grip(s, H.grips[i], cl(-(sl-.30)*.75, -.95, .5)); p.ga = p.ga || {}; p.ga[s] = cl(-(sl-.30)*.75, -.95, .5) }) }
  return p
}
// places of the hard parts for the pose that is solved now (B.gr = turn of the bar in each hand)
const m4 = () => new T.Matrix4, one = V(1, 1, 1), mir = V(-1, 1, 1)
export const HELM = V(0, 1.700, -.055)
export function hardPlaces(B, to = {}) {
  const u = B._up ||= SD.map(s => Q().setFromUnitVectors(Y, B.r[s].sh.clone().negate())), hc = B._hc ||= HELM.clone().sub(B.O[B.ix.head]), g = n => to[n] ||= m4(), p = V(), q = V(), k = Q()
  p.copy(hc).applyQuaternion(B.D[B.ix.head]).add(B.at('head')); g('helmet').compose(p.addScaledVector(q.copy(p).sub(B.at('chest')).normalize(), .002), B.D[B.ix.head], one);
  SD.forEach((s,i) => { const sc = i ? one : mir, a = B.at('foot'+s); g('foot'+s).compose(a, B.D[B.ix['foot'+s]], sc); g('shaft'+s).compose(a, k.copy(B.D[B.ix['shin'+s]]).multiply(u[i]), sc); g('glove'+s).compose(B.gr[s].o, B.gr[s].q, sc) })
  return to
}
