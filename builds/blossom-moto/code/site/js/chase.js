// THE CAMERA OF THE PLAYER. In the game it has to stay behind the player all the time, otherwise the ring and the end cannot be ridden. The film keeps camera.js, this one never touches it.
// It hangs about 5 m behind him and 2 m over his tyres, on the line in which he MOVES, not the line in which the bike points: rear wheel out, whip and backflip turn in front of it. He stands in the lower middle, the road ahead is above him.
// The horizon stays calm. Only in the ring the up of the camera is the up of the road, so it rides through the ring behind him. It stays over the road (gates, rocks, branches and the edge of a roof are beside it) and over its surface.
// ?chase shows the pilot's ride in this view, for pictures and tests.
import * as K from './track.js'
const {clamp,mix,sm} = K, TAU = Math.PI*2, RAD = Math.PI/180, LP = K.zone('loop'), GAPS = K.ZONES.filter(z => z.kind === 'gap'), LAST = GAPS[GAPS.length-1]
// d up: metres behind his middle and over it; y: where his chest stands in the picture (-1..1); fov: opening in degrees standing and how much more at full speed; head tilt: how quickly it turns with him and nods, 1/s;
// rise fall: share of the slope it takes over uphill and downhill; land: share of the angle towards the landing it looks down; roll: share of his lean; ahead: how far the lens looks into the next bend; ring: metres behind and over the road in the ring
export const VIEW = {d:4.7, up:1.12, y:-.27, fov:58, fast:9, head:15, tilt:5, rise:.45, fall:.85, land:.8, roll:.08, ahead:4.2, ring:[5.2, 2.15], ringY:-.22}
const add = (a,b,k=1) => [a[0]+b[0]*k, a[1]+b[1]*k, a[2]+b[2]*k], dot = (a,b) => a[0]*b[0]+a[1]*b[1]+a[2]*b[2], nrm = a => { const l = Math.hypot(a[0], a[1], a[2]) || 1; return [a[0]/l, a[1]/l, a[2]/l] }, crs = (a,b) => [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]], lerp = (a,b,k) => [mix(a[0], b[0], k), mix(a[1], b[1], k), mix(a[2], b[2], k)]
const spr = (S,k,g,w,dt) => { const v = k+'_', x = S[k]-g, e = Math.exp(-w*dt), c = S[v]+w*x; S[k] = g+(x+c*dt)*e; S[v] = (S[v]-w*c*dt)*e }
export class Chase {
  constructor(way,turn,upright) { this.way = way; this.turn = turn; this.upright = upright; this.S = null }
  view(dt,r,asp) {
    if (this.S && Math.hypot(r.x-this.S.x, r.y-this.S.y, r.z-this.S.z) > 3+r.v*dt*3) this.S = null      // he is somewhere else: after a fall he starts again further back
    const V = VIEW, first = !this.S, S = this.S ||= {}, set = (k,g,w) => { if (first) { S[k] = g; S[k+'_'] = 0 } else spr(S, k, g, w, dt) }
    const [qx,qy,qz,qw] = r.q, o = K.at(r.s), zn = K.zoneAt(r.s), M = [r.x+2*(qx*qy-qw*qz)*.92, r.y+(1-2*(qx*qx+qz*qz))*.92, r.z+2*(qy*qz+qw*qx)*.92]      // the middle of bike and rider: it stays where it is while the bike turns around it
    const ring = sm(LP.a-9, LP.a+4, r.s)*(1-sm(LP.b-2, LP.b+12, r.s)), slow = first && !r.air ? 0 : sm(1, 5, r.v), D = nrm(add([o.f[0]*(1-slow), o.f[1]*(1-slow), o.f[2]*(1-slow)], [r.vx, r.vy, r.vz], slow/Math.max(1, r.v)))
    if (r.mode === 'crash' && !first) { S.x = r.x; S.y = r.y; S.z = r.z; S.fell = (S.fell || 0)+dt; const F = nrm(add(add(M, [0, .3, 0]), S.P, -1)); return {P:S.P, F:nrm(lerp(S.F, F, .8*sm(0, .5, S.fell))), Up:S.Up, fov:S.fov} }
    S.fell = 0; S.x = r.x; S.y = r.y; S.z = r.z
    // where he goes: direction on the map, and a calm part of the slope
    { let h = Math.atan2(D[0], -D[2]); if (Math.abs(D[1]) > .85 || ring > .5) h = Math.atan2(o.f[0], -o.f[2]); if (zn === LP && ring > .5) h = LP.h; if (!first) h = S.h+(h-S.h)-TAU*Math.round((h-S.h)/TAU); set('h', h, V.head) }
    let p; if (r.air && zn !== LAST && zn.kind === 'gap') { const e = K.at(zn.b+3), dx = e.x-M[0], dy = e.y-M[1], dz = e.z-M[2]; p = clamp(Math.atan2(dy, Math.max(6, Math.hypot(dx, dz)))*V.land, -.62, .14) } else if (r.air && zn === LAST) p = clamp(Math.asin(clamp(D[1], -1, 1))*.35, -.14, .10); else { const a = K.at(r.s+2+r.v*.12), q = K.zoneAt(a.s).kind === 'gap' ? o.p : (o.p+a.p)/2, u = Math.atan2(Math.sin(q), Math.cos(q)); p = ring > .5 ? 0 : u*(u > 0 ? V.rise : V.fall) }
    set('p', p, V.tilt); set('lag', clamp(r.aF, -8, 12)*.05, 3); set('v', r.v, 2); set('lean', r.air ? 0 : r.lean*(1-ring), 5); set('ahead', r.air ? 0 : clamp(-this.turn(r.s+4+r.v*.5)*V.ahead, -.17, .17)*(1-ring), 3)
    const tl = r.landT, hit = r.air || tl > 2 ? 0 : Math.min(1.5, r.landV/4)*Math.exp(-6*tl)*Math.sin(TAU*1.8*tl)*sm(0, .05, tl), d = V.d+S.lag+.012*S.v, cp = Math.cos(S.p), f = [Math.sin(S.h)*cp, Math.sin(S.p), -Math.cos(S.h)*cp]
    let P = add(add(M, f, -d), [0, 1, 0], V.up-hit*.16), U = [0, 1, 0]
    // over the road and between what stands beside it: a soft push back, so nothing jumps when the road begins or ends under the lens
    let cx = 0, cy = 0, near = 14; { const q = K.locate(P[0], P[1], P[2], r.s-d, 9), w = K.at(q.s), on = w.zone.kind !== 'gap' && ring < .5; if (on) { let lim = w.w+(w.zone.kind === 'roof' ? -1 : .1); if (r.air) lim = Math.max(lim, Math.abs(r.side)); for (const g of K.GATES) if (g.s-q.s < 2.5+r.v*.25 && q.s-g.s < 2.5) { lim = Math.min(lim, g.hw-g.r-.75); near = 24 } cx = clamp(q.t, -lim, lim)-q.t; cy = Math.max(0, 1.25-q.u); S.r = w.r; S.n = w.n } else if (r.air && zn !== LAST && zn.kind === 'gap') { const e = K.at(zn.b+.5, clamp(r.side, -8, 8)), a = Math.hypot(e.x-P[0], e.z-P[2]); cy = Math.max(0, e.y+1.3-P[1])*sm(7, 2, a); S.r = e.r; S.n = [0, 1, 0] } set('cx', cx, near); set('cy', cy, 14); if (S.r) P = add(add(P, S.r, S.cx), S.n, Math.max(S.cy, cy > .8 ? cy-.8 : 0)) }
    // over the edge of a roof or a ramp: he is in the air and already falls behind it, the lens is still in front of it. It goes up until it sees him over the edge
    { let up = 0; if (r.air && zn.kind === 'gap' && ring < .5) { const g = K.at(zn.a-.3, clamp(r.side, -8, 8)), ex = g.x-P[0], ez = g.z-P[2], hx = M[0]-P[0], hz = M[2]-P[2], k = (ex*hx+ez*hz)/Math.max(.1, hx*hx+hz*hz), roof = K.zoneAt(zn.a-1).kind === 'roof'; if (k > .02 && k < .9) up = clamp((g.y+(roof ? .75+.16*Math.abs(r.side) : .6)-(P[1]+(M[1]-.3-P[1])*k))/(1-k), 0, 3.4) } set('up', up, 9); P[1] += S.up }
    let y = V.y
    if (ring > 0) { const a = this.way(r.s-V.ring[0]-S.lag, 2.5), b = this.way(r.s-1.5, 3), Q = add(add(a.p, a.r, r.side*.9), a.n, V.ring[1]); P = lerp(P, Q, ring); U = nrm(lerp(U, b.n, ring)); y = mix(y, V.ringY, ring) }
    // turn the lens until his chest stands where it should
    const fov = this.upright(V.fov+V.fast*sm(12, 36, S.v), asp), tV = Math.tan(fov*RAD/2), tH = tV*asp, C = add(M, ring > 0 ? nrm(lerp([0, 1, 0], o.n, ring)) : [0, 1, 0], .22-hit*.05), G = nrm(add(C, P, -1)); let X = nrm(crs(G, U)), Y = crs(X, G)
    const F = nrm(add(add(G, X, -S.ahead*tH), Y, -y*tV)); X = nrm(crs(F, U)); Y = crs(X, F); const ro = S.lean*V.roll, Up = add([Y[0]*Math.cos(ro), Y[1]*Math.cos(ro), Y[2]*Math.cos(ro)], X, Math.sin(ro))
    S.P = P; S.F = F; S.Up = Up; S.fov = fov; return {P, F, Up, fov}
  }
}
