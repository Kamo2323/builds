// THE OLD CHERRY TREES of the first half (pictures 01 to 05). Shapes are grown by tools/trees/grow.py, flowers come from flowers.js. This file places them, gives them bark and moss, and sorts them by distance.
import * as T from 'three'
import {mat} from './core.js'
import {Blossoms,WIND,rng,shuffle} from './flowers.js'
import {landY} from './land.js'
import {isleTrees} from './isletrees.js'
// ---- bark: deep furrows on thick wood, the ringed skin of cherry on thin wood, moss on the upper sides, pale lichen. vC = occlusion, root of the thickness, own number, movement
const BARK = `
float th=vC.y*vC.y*.5,big=smoothstep(.022,.060,th),q0=n3(vP*1.7),q1=n3(vP*7.+3.),q2=fb3(vP*19.);
vec4 a0=texture(tB0,vU),a1=texture(tB1,vU*vec2(1.,.8)),n0=texture(tB2,vU),n1=texture(tB3,vU*vec2(1.,.8));
vec2 u2=vU*vec2(2.,2.3)+vec2(.37,.11)+.05*vec2(q0,q1);vec4 a2=texture(tB0,u2),n2=texture(tB2,u2);float fine=smoothstep(.010,.030,th)*smoothstep(.30,.09,th);   // limbs: a second, finer bark, so that they are never smooth
vec3 c=mix(a1.rgb*vec3(.62,.50,.47),a0.rgb*vec3(.62,.54,.48),big);float h=mix(a1.a,a0.a,big),o=mix(n1.a,n0.a,big);
c*=mix(.70,1.75,h)*(.8+.5*q0)*mix(1.,mix(.52,1.42,smoothstep(.15,.75,a2.a)),fine);h=mix(h,h*.5+a2.a*.5,fine);c=mix(c,vec3(.115,.080,.066)*(.7+.6*q1),smoothstep(.016,.006,th)*.8);
vec3 m=mix(un(n1)*vec3(1.1,1.1,1.),un(n0)*vec3(1.7,1.7,1.),big);m.xy+=un(n2).xy*1.5*fine;N=tnorm(G0,vP,vU,normalize(m));ro=mix(n1.b,n0.b,big)*.35+.6;
float li=smoothstep(.60,.72,n3(vP*5.3+11.)*.6+q2*.5)*smoothstep(.012,.05,th)*.75;c*=vec3(1.20,.95,.76);c=mix(c,vec3(.27,.27,.20)*(.7+.6*q2),li*.55);                         // lichen
float up=G0.y*.75+.25*N.y,ms=smoothstep(.20,.72,up+(q0-.5)*1.1+(q1-.5)*.7-.14+uMoss)*smoothstep(.014,.06,th)*smoothstep(.1,.45,q2+.25);        // moss grows on top, into the furrows first
ms*=mix(1.,.55,h);vec3 mc=mix(vec3(.040,.058,.012),vec3(.125,.138,.030),q2*q2*1.7)*(.75+.5*q1);c=mix(c,mc,ms);ro=mix(ro,.97,ms);N=normalize(mix(N,bump(G0,vP,(q2+.5*n3(vP*160.))*.010),ms*.8));tr=mc*ms*.35;
alb=c;ao=vC.x*mix(.45+.55*o,1.,ms*.6);`
export async function woodMat(ctx,{moss=0,shroud=null}={}) {
  const [a,b,c,d] = await ctx.texs('bark_brown_02_c', 'sakura_bark_c', 'bark_brown_02_n', 'sakura_bark_n')
  return mat({name:'cherry wood', color:true, side:T.DoubleSide, shroud, uni:{tB0:{value:a}, tB1:{value:b}, tB2:{value:c}, tB3:{value:d}, uMoss:{value:moss}}, decl:'uniform sampler2D tB0,tB1,tB2,tB3;uniform float uMoss;', vdecl:WIND, wvert:'{vec3 dw=sway(w,vC.w);w+=dw;wp+=dw;}', frag:'vec3 G0=normalize(vN);'+BARK})
}
// ---- WHERE THEY STAND
const HERO = {s1:.32, s2:.42, r1:.4, r2:.36, r3:.4, j1:.38, j2:.5, h3:.42}                    // grown for one place each: tint
// [shape, s, t, turn: null = finds its own | 'out' = leans away from the road | deg, size, sink (m), tint 0..1, turn added]. On the ridge they move closer to the road until they stand on rock
const PLACES = [
  // round 2: the valley behind the gates stays open. Two trees frame the first picture (s1, s2), the others stand beside the gates or far down where the road falls away
  ['b', 12,-9.2, null, 1.2, .1, 0.33], ['b', 12, 9.6, null, 1.15, .1, 0.51], ['c', 4,-11, null, 1.1, .1, 0.41], ['a', 4, 10.5, null, 1.1, .1, 0.24],
  ['a', 40, -10.5, null, 1.0, .1, 0.33], ['c', 49, 10.4, null, 1.0, .1, 0.38], ['c', 56, -8.8, null, 1.05, .1, 0.42], ['k', 67,-6.4, 'out', 1.2, .4, 0.22], ['k', 75, 5.2, 'out', 1.3, .5, 0.4],
  // the knife edge
  ['k', 98, 5.3, 'out', 1.3, .5, 0.58, 25], ['d', 110, 4.8, 'out', 1.3, .5, 0.38], ['l', 127, 4.8, 'out', 1.35, .5, 0.26, 30], ['l', 133,-4.8, 'out', 1.2, .5, 0.09, -10], ['k', 137, 5.2, 'out', 1.1, .5, 0.14, 10],
  ['k', 151, 4.8, 'out', 1.25, .5, 0.19, -20], ['k', 145,-4.8, 'out', 1.2, .5, 0.32], ['l', 158,-4.8, 'out', 1.35, .5, 0.23], ['d', 163, 4.6, 'out', 1.2, .4, 0.33], ['l', 172, 4.8, 'out', 1.1, .5, 0.69],
  // the pillar he lands on
  ['d', 253,-6.6, 'out', 1.1, .3, 0.16], ['e', 256, 6.2, 'out', 1.7, .2, 0.16], ['c', 272, 7.2, null, 1.25, .3, 0.27], ['a', 263,-6.8, null, 1.3, .4, 0.54], ['d', 264, 6.4, 'out', 1.3, .2, 0.18], ['a', 275,-6.6, null, 1.2, .3, 0.61], ['l', 279, 6.6, 'out', 1.4, .3, 0.06, 30]
]
// the big trees are stored in 16 bit steps (slim in tools/trees/grow.py): back to metres
export const fat = L => { for (const g of Object.values(L)) { const Q = g.userData.q; if (!Q) continue
  for (const k in Q) if (k === 'index') { const a = g.index.array, n = a.length, o = new (g.attributes.position.count > 65535 ? Uint32Array : Uint16Array)(n); let v = 0; for (let i = 0;i < n;i++) o[i] = v += a[i]; g.setIndex(new T.BufferAttribute(o, 1)) }
    else { const [c,h] = Q[k], b = g.attributes[k], a = b.array, w = b.itemSize, o = new Float32Array(a.length); for (let i = 0;i < a.length;i++) o[i] = a[i]*h[i%w]+c[i%w]; g.setAttribute(k, new T.BufferAttribute(o, w)) } } return L }
const SUNGAP = .044
const ROCKS = [['j2', 2.1, .50, .85, .30], ['j1', 4.4, .46, .85, .30], ['r3', 5.2, .40, .8, .30]]      // [tree, turn, width, height, how far its roots sink in]
// little ones that cling to a wall: [shape, s, side, metres below the road, size, tint]
const WALLS = [      // side 0 = the face one sees while flying towards it; then the last number is the place across
  ['k', 244, 0, 5, .62, .25, -7], ['k', 244, 0, 4.6, .60, .08, 3.6], ['k', 244, 0, 6.6, .56, .10, -1.8], ['k', 244, 0, 5.5, .5, .25, 8.5], ['k', 244, 0, 12.5, .78, .10, -3.2], ['k', 244, 0, 17, .78, .12, 5.5], ['k', 244, 0, 24, .8, .12, -5],
  ['e', 246, 1, 7, 1.3, .4], ['e', 252, -1, 5, 1.5, .4], ['k', 256, 1, 13, .55, .35], ['e', 262, 1, 6, 1.4, .5], ['k', 266, -1, 11, .6, .3], ['e', 270, 1, 18, 1.5, .4], ['e', 250, 1, 23, 1.4, .3], ['e', 260, -1, 20, 1.6, .5], ['k', 274, 1, 10, .55, .45],
  ['e', 100, 1, 8, 1.6, .4], ['k', 116, 1, 9, .7, .4], ['e', 128, -1, 9, 1.6, .4], ['k', 142, -1, 11, .7, .3], ['e', 150, 1, 9, 1.6, .5], ['k', 168, -1, 9, .7, .4], ['e', 178, 1, 8, 1.6, .4], ['e', 176, -1, 13, 1.6, .4], ['k', 183, 1, 6, .6, .3], ['e', 90, -1, 9, 1.6, .4], ['e', 108, -1, 14, 1.8, .4]
]
// [shape, a point the eye looks at: x y z, size, tint, turn]
const CRACKS = [['k', 97, 15.5, -314, 1.55, .30, .2], ['l', 97, 4.5, -309, 1.15, .22, -.4], ['k', 98, 20.5, -303, .95, .40, -.1]]
export async function build(ctx) {
  const STAGE = (ctx.Q.get('stage') || '').split(',')                                   // ?stage=a,b tries new shapes (STAGE=stage/ tools/py tools/trees/grow.py a b)
  const {K} = ctx, names = ['a','b','c','d','e','k','l',...Object.keys(HERO)], S = Object.fromEntries(await Promise.all(names.map(async n => [n, fat(await ctx.bin((STAGE.includes(n) ? 'trees/stage/' : 'trees/')+n))]))), wm = await woodMat(ctx, {moss:-.20}), group = new T.Group, R = rng(9), trees = [], groups = []
  const m4 = new T.Matrix4, v = new T.Vector3, q = new T.Quaternion, q2 = new T.Quaternion, Y = new T.Vector3(0, 1, 0), oo = {}, note = []
  const stand = ctx.Q.has('stand') ? null : await fetch('./assets/trees/stand.json').then(r => r.ok ? r.json() : null).catch(() => null)
  // the ground: rays against the real rock when it is there, else the plan of the land
  const rock = ctx.get('rock')?.group, tiles = [], ray = new T.Raycaster; ray.firstHitOnly = true
  if (rock) { rock.updateMatrixWorld(true); rock.traverse(o => { if (o.isMesh && !o.isInstancedMesh && o.geometry.index) { if (!o.geometry.boundingSphere) o.geometry.computeBoundingSphere(); tiles.push([o, o.geometry.boundingSphere.clone().applyMatrix4(o.matrixWorld)]) } }) }
  const cast = (o,d,far=80) => { ray.set(o, d); ray.far = far; let h = null; for (const [x,b] of tiles) if (ray.ray.intersectsSphere(b)) for (const e of ray.intersectObject(x, false)) if (!h || e.distance < h.distance) h = {distance:e.distance, point:e.point.clone(), normal:e.face.normal.clone().transformDirection(x.matrixWorld)}; return h }
  const down = (x,y,z,far=60) => cast(new T.Vector3(x, y, z), new T.Vector3(0, -1, 0), far)
  // is this place free for him and the camera?
  const l_w = s => K.at(s, 0, 0, oo).w, near2 = {}, inWay = (x,y,z,s0) => { const N = near2[s0] ||= Array.from({length:11}, (_,i) => { const a = K.at(s0-10+i*2); return [a.x, a.z] }); let c = 1e9; for (let i = 0;i < 11;i++) { const a = N[i][0]-x, b = N[i][1]-z, d = a*a+b*b; if (d < c) c = d } if (c > 24) return false; const l = K.locate(x, y, z, s0, 9); const t = Math.abs(l.t); if (t < 5 && l.u > -1) for (const g of K.GATES) if (Math.abs(g.s-l.s) < .8 && t < g.hw+1 && l.u < g.hgt+1.4) return true; return t < l_w(l.s)+1.2 && l.u < 4.5 && l.u > -1.5 }
  const bloomOf = (id,M,tint,test,keep=1,big=1) => {
    const B = S[id].bloom.attributes, n = Math.floor(B.position.count*keep), P = B.position.array, D = B.d.array, E = B.e.array, out = new Float32Array(n*12), e = M.elements, k = Math.hypot(e[0], e[1], e[2]); let w = 0
    for (let i = 0;i < n;i++) {
      const a = P[i*3], b = P[i*3+1], c = P[i*3+2], x = e[0]*a+e[4]*b+e[8]*c+e[12], y = e[1]*a+e[5]*b+e[9]*c+e[13], z = e[2]*a+e[6]*b+e[10]*c+e[14]; if (test && test(x, y, z)) continue
      const p = D[i*4], g = D[i*4+1], h = D[i*4+2], o = w++*12; out[o] = x; out[o+1] = y; out[o+2] = z; out[o+3] = D[i*4+3]*big; out[o+4] = (e[0]*p+e[4]*g+e[8]*h)/k; out[o+5] = (e[1]*p+e[5]*g+e[9]*h)/k; out[o+6] = (e[2]*p+e[6]*g+e[10]*h)/k; out[o+7] = R()*6.283; out[o+9] = E[i*2]; out[o+10] = tint-.12+(R()-.5)*.35; out[o+11] = E[i*2+1]
    }
    return out.subarray(0, w*12)
  }
  const made = []                                                                       // what was found, so that it can be written down (tools/trees/stand.sh)
  // the first picture: a small gap between the flowers through which the sun looks at the camera of the start (place of the eye, half width of the gap as a share of the distance)
  const E0 = K.at(7.54, .22, 1.56), EYE = [E0.x, E0.y, E0.z], S_ = K.SUNV, sunGap = (x,y,z) => { const a = x-EYE[0], b = y-EYE[1], c = z-EYE[2], d = a*S_[0]+b*S_[1]+c*S_[2]; return d > 5 && d < 60 && Math.hypot(a-S_[0]*d, b-S_[1]*d, c-S_[2]*d) < d*SUNGAP+.10 }
  const plant = (id,M,tint,s0,near) => {
    if (near) made.push([id, M.toArray().map(v => +v.toFixed(3)), tint, s0])
    const t = S[id], wood = new T.Mesh(t.wood0, wm), k = M.getMaxScaleOnAxis(); wood.matrixAutoUpdate = false; wood.matrix.copy(M); group.add(wood)
    trees.push({wood, L:[t.wood0, t.wood1, t.wood2], c:new T.Vector3().setFromMatrixPosition(M), r:t.wood0.boundingSphere.radius*k}); groups.push({data:bloomOf(id, M, tint, near ? (x,y,z) => inWay(x, y, z, s0) || s0 < 70 && sunGap(x, y, z) : id[0] === 's' ? sunGap : null)})
  }
  const film = ctx.film && !ctx.Q.has('like'), NW = film ? 26 : 10, NEAR = film ? [5, 13, 36] : undefined                                       // in the film real flowers reach much further
  for (const id in HERO) if (id !== 'h3') plant(id, m4.makeTranslation(...S[id].wood0.userData.origin).clone(), HERO[id], 0, false)
  const sig = tiles.map(([x]) => x.geometry.index.count).reduce((a,b) => a+b, 0)+tiles.length*1e-3, stands = ([,M]) => { if (Math.abs(M[1]) > 1e-6) return true; const h = down(M[12], M[13]+6, M[14], 20); return h && h.point.y > M[13]-.05 && h.point.y < M[13]+.8 }
  const lost = stand && rock && stand.sig !== sig ? stand.near.filter(q => q[3] >= 60 && !stands(q)).map(q => q[0]+'@'+q[3]) : []
  const old = stand && (!rock || stand.sig === sig || lost.length < 4) ? stand : null   // the list fits as long as the rock is the same, or at least the ground under every tree of the ridge and the pillar
  if (old) for (const [id,M,tint,s] of old.near) if (!(id === 'l' && (s === 95 || s === 106))) plant(id, m4.fromArray(M).clone(), tint, s, true)
  // no wood may hang into the way: how many of its corners do, for this place, turn and size?
  const bad = (id,s,x,y,z,an,size,lim) => { const W = S[id].wood1.attributes.position, st = Math.max(1, Math.floor(W.count/700)), c = Math.cos(an)*size, d = Math.sin(an)*size; let b = 0; for (let i = 0;i < W.count && b <= lim;i += st) { const X = W.getX(i), Z = W.getZ(i); if (inWay(x+X*c+Z*d, y+W.getY(i)*size, z-X*d+Z*c, s)) b++ } return b }
  for (const [id,s,t0,turn,size0,sink,tint,more=0] of old ? [] : PLACES) {
    const sd = Math.sign(t0); let t = t0, o, y = null; const g = () => { o = K.at(s, t); const h = down(o.x, o.y+6, o.z); y = h ? h.point.y : s < 186 ? landY(o.x, o.z) : null }
    for (;;) { g(); if (s < 60 || (y !== null && y > o.y-1.7) || Math.abs(t) < o.w+1.3) break; t -= sd*.25 }
    if (y === null) { note.push(`${id}@${s}`); y = o.y-.5 }
    const out = -o.h+(sd < 0 ? Math.PI : 0)+more*Math.PI/180; let best = 1e9, B = [out, size0]
    search: for (const k of [1, .88, .76, .64, .52]) for (let a = 0;a < 16;a++) { const an = turn === null ? a/16*Math.PI*2+s : out+(a%2 ? 1 : -1)*Math.ceil(a/2)*.13, b = bad(id, s, o.x, y-sink, o.z, an, size0*k, best); if (b < best) { best = b; B = [an, size0*k] } if (!b) break search }
    if (best) { note.push(`${id}@${s} in the way ${best}, left out`); continue }
    plant(id, m4.compose(v.set(o.x, y-sink, o.z), q.setFromAxisAngle(Y, B[0]), new T.Vector3(B[1], B[1], B[1])).clone(), tint, s, true)
  }
  // growing out of a wall: the foot in the rock, bent up towards the light
  for (const [id,s,sd,dep,size,tint,across=0] of old ? [] : WALLS) {
    const b = K.at(s, across), a = sd ? K.at(s, sd*32) : K.at(s-2, across), d = new T.Vector3(b.x-a.x, 0, b.z-a.z).normalize(); if (!sd) { a.x = b.x-d.x*34; a.z = b.z-d.z*34 } const h = cast(new T.Vector3(a.x, b.y-dep, a.z), d, sd ? 40 : 60); if (!h) { note.push(`wall ${id}@${s}`); continue }
    const n = h.normal; if (n.dot(d) > 0) n.negate(); const az = Math.atan2(-n.z, n.x); q.setFromAxisAngle(Y, az); q2.setFromAxisAngle(new T.Vector3(0, 0, 1).applyQuaternion(q), -.55); plant(id, m4.compose(h.point.addScaledVector(d, .12), q2.multiply(q), new T.Vector3(size, size, size)).clone(), tint, s, true)
  }
  // small crooked trees that grow out of cracks of the great cliff, right of the waterfall (round 3: instead of four pink bushes without a stem). Looked at from the second jump
  for (const [id,x,y,z,size,tint,turn] of old ? [] : CRACKS) {
    const e = K.at(302, 4, 3), d = new T.Vector3(x-e.x, y-e.y, z-e.z).normalize(), h = cast(new T.Vector3(e.x, e.y, e.z), d, 160); if (!h) { note.push(`crack ${id}@${z}`); continue }
    const n = h.normal; if (n.dot(d) > 0) n.negate(); const az = Math.atan2(-n.z, n.x)+turn; q.setFromAxisAngle(Y, az); q2.setFromAxisAngle(new T.Vector3(0, 0, 1).applyQuaternion(q), -.62); plant(id, m4.compose(h.point.addScaledVector(d, .25), q2.multiply(q), new T.Vector3(size, size, size)).clone(), tint, 302, true)
  }
  // on the pillars far out in the clouds: few and larger clusters, thin wood, one draw call for all wood of a shape
  const inst = {}, outside = old ? old.out : []
  if (rock && !old) {
    const P = []; rock.traverse(o => { if (!o.isInstancedMesh || o.geometry.index?.count < 9) return; const M = new T.Matrix4; if (!o.geometry.boundingSphere) o.geometry.computeBoundingSphere(); for (let i = 0;i < o.count;i++) { o.getMatrixAt(i, M); const b = o.geometry.boundingSphere.clone().applyMatrix4(M), y = b.center.y+b.radius; const f = P.find(p => Math.hypot(p.x-b.center.x, p.z-b.center.z) < 22); if (f) { f.L.push([o, i]); f.y = Math.max(f.y, y) } else P.push({x:b.center.x, y, z:b.center.z, L:[[o, i]]}) } })
    const tmp = new T.Mesh; for (const p of P) {
      p.L = p.L.map(([o,i]) => { const M = new T.Matrix4; o.getMatrixAt(i, M); return [o.geometry, M] }); const all = [], n = 6+Math.floor(R()*4); let done = 0
      for (let k = 0;k < 30 && done < n;k++) {
        const a = R()*6.283, r = 1+9*R()**1.3, x = p.x+Math.cos(a)*r, z = p.z+Math.sin(a)*r; let hit = null; ray.set(new T.Vector3(x, p.y+5, z), new T.Vector3(0, -1, 0)); ray.far = 60
        for (const [g,M] of p.L) { tmp.geometry = g; tmp.material = wm; tmp.matrixWorld = M; for (const e of ray.intersectObject(tmp, false)) if (!hit || e.distance < hit.distance) hit = e } if (!hit || hit.point.y < p.y-32) continue
        const id = ['a','k','l','d','b'][Math.floor(R()*5)], size = 1.5+R()*1.4; all.push([id, [x, hit.point.y-.4, z, -a+(R()-.5), size].map(v => +v.toFixed(2)), +(.25+R()*.3).toFixed(2)]); done++
      }
      if (all.length) outside.push(all)
    }
  }
  // round 4: no tufts on the tips any more. West of the way nearly all pillars are bare (KEEPERS, pines and single trees with a visible stem come further down), only the ones right of the way keep theirs
  const far = [], wf = await woodMat(ctx, {shroud:[3000, 3500]})                             // with a shroud they stay behind the veil together with their pillars (uVeil, rock.js)
  const KEEPERS = outside.filter(L => L[0][1][0] > 0 && Math.hypot(L[0][1][0]-40, L[0][1][2]+560) > 45); outside.length = 0; outside.push(...KEEPERS.map(L => L.slice(0, L[0][1][2] > -200 ? 2 : 5))); const grown = rock && ctx.get('rock').pil ? isleTrees(ctx) : null
  if (grown) { group.add(grown.pines); for (const [id,M,t,tw] of grown.trees) { if (tw) { const g = S[id].wood2.clone(), o = new T.InstancedMesh(g, wf, 1); g.setAttribute('aI', new T.InstancedBufferAttribute(new Float32Array(4), 4)); o.setMatrixAt(0, M); o.frustumCulled = false; o.userData.casc = 4; grown.tower.add(o); (grown.bloom ||= []).push(far.length) } else (inst[id] ||= []).push(M); far.push({data:shuffle(bloomOf(id, M, t, null, 1, .5*Math.cbrt(M.determinant())))}) } }
  for (const L of outside) { const all = L.map(([id,[x,y,z,an,k],t]) => { m4.compose(v.set(x, y, z), q.setFromAxisAngle(Y, an), new T.Vector3(k, k, k)); (inst[id] ||= []).push(m4.clone()); return bloomOf(id, m4, t, null, .40, 2.4) }), d = new Float32Array(all.reduce((a,b) => a+b.length, 0)); let o = 0; for (const a of all) { d.set(a, o); o += a.length } far.push({data:shuffle(d)}) }
  for (const id in inst) { const g = S[id].wood2.clone(), L = inst[id]; g.setAttribute('aI', new T.InstancedBufferAttribute(new Float32Array(L.length*4), 4)); const o = new T.InstancedMesh(g, wf, L.length); L.forEach((M,i) => o.setMatrixAt(i, M)); o.frustumCulled = false; o.userData.casc = 4; group.add(o) }
  // ---- rock under the big ones that have no ground of their own: a needle under j2 beside the second jump, buttresses against the wall of the ridge under c1 and r2. Slim copies of one of the pillars in the clouds
  const needles = []
  if (rock && ctx.get('rock').pil) {
    const {pil,PL} = ctx.get('rock'), p = PL.find(a => a[0] === 2); let b = null, d = 1e9; if (p) for (const q of pil) { const e = Math.hypot(q.c.x-p[1], q.c.z-p[2]); if (e < d) { d = e; b = q } }
    if (b) {
      const own = new T.Matrix4, inv = new T.Matrix4().makeRotationY(p[5]).scale(new T.Vector3(p[4], p[4], p[4])).setPosition(p[1], p[3], p[2]).invert(); b.x.getMatrixAt(0, own); own.premultiply(inv)
      const stone = tiles.find(([m]) => m.material.name === 'rock' && !m.material.uniforms.tD)?.[0].material || b.x.material                                                  // the stone of the hill: never behind the veil
      for (const [id,turn,w,h,sink] of ROCKS) if (S[id]) {
        const o = S[id].wood0.userData.origin, at = y => new T.Matrix4().compose(new T.Vector3(o[0], y, o[2]), new T.Quaternion().setFromAxisAngle(Y, turn), new T.Vector3(w, h, w)).multiply(own), x = new T.InstancedMesh(b.G[0], stone, 1); x.matrixAutoUpdate = false; x.frustumCulled = false; x.userData.casc = 7
        const t = new T.Mesh(b.G[0], stone); t.matrixAutoUpdate = false; t.matrixWorld.copy(at(0)); ray.set(new T.Vector3(o[0], 30, o[2]), new T.Vector3(0, -1, 0)); ray.far = 80; const e = ray.intersectObject(t, false)[0]
        const Y0 = o[1]+sink-(e ? e.point.y : 0); x.setMatrixAt(0, at(Y0)); group.add(x); needles.push({x, G:b.G, c:new T.Vector3(...o)})
        // lower columns that lean on it, so that its outline is broken rock and no even cone: [metres to the right as the rider sees it, towards him, turn, width, height, how much lower]
        if (id === 'j2') { const E = K.at(283), r = new T.Vector3(o[0]-E.x, 0, o[2]-E.z).normalize(), f = r.clone(); r.set(-f.z, 0, f.x); for (const [dx,dz,tu,wi,he,low] of [[-2.5,-.5,.4,.30,.80,3.4],[2.3,.5,3.6,.26,.82,5.6],[-4.3,1.2,5.1,.24,.78,8.2]]) { const y = new T.InstancedMesh(b.G[0], stone, 1); y.matrixAutoUpdate = false; y.frustumCulled = false; y.userData.casc = 7; y.setMatrixAt(0, new T.Matrix4().compose(new T.Vector3(o[0]+r.x*dx-f.x*dz, Y0-low, o[2]+r.z*dx-f.z*dz), new T.Quaternion().setFromAxisAngle(Y, tu), new T.Vector3(wi, he, wi)).multiply(own)); group.add(y); needles.push({x:y, G:b.G, c:new T.Vector3(...o)}) } }
      }
    }
  }
  // ---- h3 on its floating rock beside the flight to the sky road (picture 08). Rock, grass and roots are copies of the first isle of skyisles.js; it rises out of the clouds from s 490, when he leaves the last roof, and drifts in from the left: before that it stood on the tip of the roof and behind his shoulders
  const h3 = {g:new T.Group, o:S.h3.wood0.userData.origin, rock:false, S0:490}; h3.g.visible = false; h3.w = new T.Mesh(S.h3.wood0, wm); h3.w.position.set(...h3.o); h3.g.add(h3.w); h3.b = new Blossoms(ctx, {groups:[{data:bloomOf('h3', new T.Matrix4().makeTranslation(...h3.o), .42, null)}], near:NEAR}); h3.g.add(h3.b.group); group.add(h3.g)
  const isle = s => {
    const k = (s-h3.S0)/40, q = Math.min(1, Math.max(0, k)); h3.g.visible = k > 0 && s < 640; if (!h3.g.visible) return
    if (!h3.rock) { let m = null; ctx.get('skyroad')?.group?.traverse(x => { if (!m && x.isMesh && x.material.name === 'isle') m = x }); if (m) { h3.rock = true; const K0 = 7/9; for (const x of m.parent.children.slice(0, 3)) if (x.isMesh) { const c = new T.Mesh(x.geometry, x.material); c.scale.copy(x.scale).multiplyScalar(K0); c.position.set(h3.o[0], h3.o[1]-.35, h3.o[2]); c.userData.casc = 5; h3.g.add(c) } } }
    h3.g.position.y = -60*(1-q)**2; h3.g.position.x = -44*(1-q)**1.3; const c = ctx.cam.position, d = Math.hypot(c.x-h3.o[0], c.y-h3.o[1], c.z-h3.o[2])-10; h3.w.geometry = d < (film ? 40 : 12) ? S.h3.wood0 : S.h3.wood1; h3.b.update(ctx.cam)
  }
  if (note.length) console.warn('trees without ground:', note.join(' '))
  const bloom = new Blossoms(ctx, {groups, near:NEAR}); group.add(bloom.group); const bloomF = new Blossoms(ctx, {groups:far, shroud:[3000, 3500]}); group.add(bloomF.group); group.updateMatrixWorld(true)
  return {group, bloom, trees, plant, stand:{sig, near:made, out:outside}, note, sig, lost, update(t,dt,r) { const c = ctx.cam.position; isle(r?.s ?? 0); if (grown) { grown.west.visible = !(r?.s > 333); const on = grown.tower.visible = !(r?.s > 271 && r.s < 408); for (const i of grown.bloom || []) bloomF.groups[i].on = on } for (const n of needles) { const d = c.distanceTo(n.c); n.x.visible = d < 260; n.x.geometry = n.G[Math.min(d < 60 ? 0 : d < 140 ? 1 : 2, n.G.length-1)] } for (const t of trees) { const d = c.distanceTo(t.c)-t.r; const l = d < NW ? 0 : d < 60 ? 1 : 2; t.wood.geometry = t.L[l]; t.wood.userData.casc = l ? 7 : 3 } bloom.update(ctx.cam); bloomF.update(ctx.cam) }}
}
