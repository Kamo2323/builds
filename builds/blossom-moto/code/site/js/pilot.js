// THE PILOT. Rides the whole way like somebody who does nothing else, through the same inputs a player has (throttle, brake, steer, jump, lean, flip). The film is his ride.
// He knows two things beforehand: the calmest line through the curves (side of the road, metres) and how fast every place may be taken.
import * as K from './track.js'
const {clamp,mix,sm,DS,G,N} = K
// ---- numbers to tune
export const TOP = {start:34, brink:34, dive:36, bowl:34, ridgeA:32, ridgeB:30.8, ridgeC:31, pillarA:33, pillarB:30, kick2:27.1, roof1a:33, roof1b:31.5, roof2a:32, sky1:30, sky2:31, loop:33, sky3:30.5, sky4:33, branchA:34, branchB:29.5, lip:24.5}   // m/s, never faster than this
export const SIDE_G = 27                                                  // m/s2 he dares to lean into in curves
export const EASE = [[0, 7.6], [13.5, 7.9], [16, 9.1], [20, 10.6], [25, 12.0], [33, 14.6], [42, 18.3], [52, 22.4], [62, 26.8], [74, 30.4], [82, 32]]          // place, m/s
export const LIP = {}                                                       // m/s at a lip instead of the design speed of the gap
// tricks: whip = how far (-1..1, + = nose to the right), from .. until: share of the flight in which he holds it
export const TRICK = {jump1:{whip:1, a:.06, b:.56}, jump2:{whip:1, a:.0, b:.60, nose:1}, jump3:{whip:-1, a:.04, b:.56}, jump4:{whip:.8, a:.03, b:.50}, flip:{flip:1, whip:-1, a:.01, b:.8}}
// how far from the middle his line may go, metres (otherwise half the road less .85)
export const ROOM = {start:.5, dive:.7, bowl:.9, ridgeA:32, ridgeB:30.8, ridgeC:1.25, roof1a:2, roof1b:2, roof1c:2, roof2a:2, roof2b:2, loop:.7}
let PLANNED = null
function plan(bendR, bendN) {
  if (PLANNED) return PLANNED; const n = N, line = new Float64Array(n), vm = new Float64Array(n).fill(99), Z = K.ZONES
  // stretches of ground between the gaps
  let a = 0; while (a < Z.length) {
    if (Z[a].kind === 'gap') { a++; continue } let b = a; while (b+1 < Z.length && Z[b+1].kind !== 'gap') b++
    // as little bending as possible: the sum of (kr + t'')^2 gets small, first on a coarse grid, then finer. A curve to the right is wide, inside, wide
    const s0 = Z[a].a, s1 = Z[b].b; let st, m, kr, w, t = null; const e = i => i < 1 || i > m-2 ? 0 : (t[i+1]-2*t[i]+t[i-1])/(st*st)+kr[i]
    for (const g0 of [8, 4, 2, 1]) {
      const pm = m, pt = t, ps = st; m = Math.max(5, Math.round((s1-s0)/g0)+1); st = (s1-s0)/(m-1); kr = []; w = []; t = new Float64Array(m)
      for (let i = 0;i < m;i++) { const s = Math.min(s0+i*st, s1-.3), o = K.at(s); let q = 0; for (let j = -2;j <= 2;j++) q += bendR(clamp(s+j*st/5, s0, s1-.3))/5; kr.push(q); w.push(Math.min(ROOM[o.zone.id] ?? 9, o.w-.85)*sm(1, 9, s-s0)*sm(3, 14, s1-s)); if (pt) { const x = clamp(i*st/ps, 0, pm-1.001), j = x|0; t[i] = pt[j]+(pt[j+1]-pt[j])*(x-j) } }
      for (let k = 0;k < 900;k++) for (let q = 2;q < m-2;q++) { const i = k&1 ? m-1-q : q, h = st*st, g = (e(i-1)-2*e(i)+e(i+1))*h+6e-7*h*h*t[i]; t[i] = clamp(t[i]-g/6*1.6, -w[i], w[i]) }
    }
    for (let i = Math.ceil(s0/DS);i*DS < s1 && i < n;i++) { const x = clamp((i*DS-s0)/st, 0, m-1.001), j = x|0; line[i] = t[j]+(t[j+1]-t[j])*(x-j); const c = Math.abs(j > 0 && j < m-2 ? mix(e(j), e(j+1), x-j) : 0), o = K.at(i*DS), g = Math.max(4, G*o.n[1]+20*20*bendN(i*DS)), tilt = -G*o.r[1]*Math.sign(kr[j]); vm[i] = Math.min(TOP[o.zone.id] ?? 31, Math.sqrt((SIDE_G+Math.max(0, tilt))/Math.max(c, .003))) }
    const j = Math.min(n-1, Math.floor(s1/DS)), nx = Z[b+1]; if (nx) { const v = LIP[nx.id] ?? nx.v; for (let i = j-3;i <= j;i++) vm[i] = Math.min(vm[i], v+.15) }
    a = b+1
  }
  for (const z of Z) if (z.kind === 'gap') for (let i = Math.floor(z.a/DS);i*DS < z.b;i++) vm[i] = 60
  // the film begins at 4 m/s: what he wins there he gives back between the first gates and the end of the dive, so that the clock from 4 s on stays the old one
  if (RIDE.ROLL) for (let i = 0;i < 82/DS;i++) { const s = i*DS; let k = 0; while (k < EASE.length-2 && EASE[k+1][0] < s) k++; const [a0,v0] = EASE[k], [a1,v1] = EASE[k+1]; vm[i] = Math.min(vm[i], mix(v0, v1, clamp((s-a0)/(a1-a0), 0, 1))) }
  // brake early enough, and do not ask for more than the engine has
  const br = 6.5; for (let i = n-2;i >= 0;i--) { const o = K.at(i*DS), g = G*o.f[1]; vm[i] = Math.min(vm[i], Math.sqrt(vm[i+1]**2+2*DS*Math.max(1.2, br+g))) }
  // the same for a player who does not know the line: slower in the curves
  const slow = g => { const vp = Float64Array.from(vm); for (let i = 0;i < n;i++) if (vm[i] < 59) { const o = K.at(i*DS), k = bendR(i*DS); vp[i] = Math.min(vm[i]+1, 29.5, Math.sqrt((g+Math.max(0, -G*o.r[1]*Math.sign(k)))/Math.max(Math.abs(k), .003))) } for (let i = n-2;i >= 0;i--) vp[i] = Math.min(vp[i], Math.sqrt(vp[i+1]**2+2*DS*5)); return vp }
  return PLANNED = {line, vm, vp:slow(13.5), vq:slow(RIDE.MAN.g)}   // vq: for a player who also steers himself
}
const rd = (a,s) => { const q = clamp(s/DS, 0, N-1.001), i = q|0; return a[i]+(a[i+1]-a[i])*(q-i) }
import * as RIDE from './ride.js'
export class Pilot {
  constructor(ride) { this.ride = ride }
  reset() {}
  get P() { return plan(RIDE.bendR, RIDE.bendN) }
  line(s) { return rd(this.P.line, s) }
  speed(s) { return rd(this.P.vm, s) }
  // only with "Riding help" from the pause menu: not much faster than the road allows, so that nobody has to know the jumps by heart
  help(S,I) { if (S.air || !this.ride.assist) return; const over = S.v-rd(this.P.vp, S.s+S.v*.2); if (over > 0) I.throttle *= clamp(1-over/1.6, 0, 1); if (over > 1) I.brake = Math.max(I.brake, clamp((over-1)/3, 0, 1)) }
  drive(S,I) {
    const P = this.P, t = S.t; I.jump = 0; I.lean = 0; I.flip = 0; I.brake = 0
    if (S.air) {
      const z = K.ZONES[Math.max(0, S.gap)], T = TRICK[z.id] || {}, k = S.airT/Math.max(.5, S.T0); I.steer = T.whip && k > T.a && k < T.b ? T.whip : 0
      if (T.flip && S.airT > .02) I.flip = 1
      if (T.nose && k > .012 && k < .66) I.lean = T.nose                        // weight forward: the nose drops early (picture 05)
      // closed throttle, short blips so that the nose stays up, and open again just before the ground
      I.throttle = S.airT < .28 ? 1 : S.tl < .25 ? .8 : k > .47 && k < .56 ? .8 : 0; return
    }
    // start: a breath, then everything the engine has while the tyre digs through the petals
    if (S.s < RIDE.START+(RIDE.ROLL ? 2.2 : 4) && t < 3) { I.throttle = t < .05 ? .35 : 1; I.steer = 0; I.lean = S.v > 1.8 ? RIDE.ROLL ? -.50 : -.62 : 0; return }
    const v = Math.max(3, S.v), b = S.s+v*.16, vw = (P.vm[Math.min(N-1, Math.round(b/DS))]), o = K.at(S.s)
    // the way back to the line and the bend of the line itself, a little ahead because the bike needs time to lean
    const l = s => rd(P.line, s), c = S.s+v*.20, l1 = (l(S.s+1)-l(S.s-1))/2, l2 = (l(c+2)-2*l(c)+l(c-2))/4, vt = v*Math.sin(S.chi), aw = clamp(v*v*l2, -16, 16)+3.6*(l1*v-vt)+4.2*(l(S.s)-S.side)
    I.steer = clamp((vt+aw/5.5)/6.5, -1, 1)
    const slope = (rd(P.vm, b+2)-rd(P.vm, b-2))/4*v, need = clamp(slope, -9, 9)*(vw < 60 ? 1 : 0)+(vw-v)*3.2+G*o.f[1]+.36*v*v/192
    I.throttle = clamp(need/7.4, 0, 1); I.brake = clamp((-need-1.2)/8, 0, 1)
    // press the bike down before every lip and let it go at the edge
    const z = o.zone, end = z.crisp ? z.b-S.s : 99; if (end < 7.5 && end > 1.1) I.jump = 1
    if (z.id === 'pillarB' && S.s > z.a+4 && S.s < z.b-3) { I.lean = -.72; I.throttle = Math.max(I.throttle, .62) }                              // small wheelie out of the pillar
    if (z.id === 'start') I.lean = S.s < z.b-9 ? -.55 : 0
  }
}
