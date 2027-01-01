// FLOATING ROCKS WITH OLD CHERRY TREES beside the road that builds itself (used by skyroad.js). They rise out of the clouds while he jumps off the last roof and hang in the air until he is gone.
// The stone is made by tools/skyroad/isle.cpp (upside down mountains of broken granite blocks with turf on top), its surface is the one of rock.js; trees and flowers come from the files of the trees part.
import * as T from 'three'
import {mat,val} from './core.js'
import {DECL,FRAG} from './rock.js'
import {woodMat} from './trees.js'
import {Blossoms,petalGeo,WIND,rng} from './flowers.js'
import {pn} from './road.js'
import {REAL} from './look.js'
import * as K from './track.js'
const {mix,sm,clamp} = K
// The old road to the tree, its roots and the small island beside it come out of the clouds as one body: metres below their place when the bike is at S (24.3 to 25.6 s of the film). The ridden limb of bigtree.js follows the same curve
export const RISE0 = 638, RISE1 = 672, DEEP = 30, RISE = S => S >= RISE1 ? 0 : -DEEP*Math.pow(1-clamp((S-RISE0)/(RISE1-RISE0), 0, 1), 2.2)
// [x, y (top), z, radius, which stone, number of its own, S at which it starts to rise, trees: [shape, x, z, turn deg, size, tint, near version?]]
export const ISLES = [
  [16, -54, -576, 9, 'i0', 3, 486, [['c1', -.5, .5, 200, 1.15, .42, 0], ['d', 4.6, 2.2, -30, 1.3, .55, 0]]],
  [150, -50, -585, 7.6, 'i1', 23, 495, [['a', 0, 0, 120, 1.7, .45, 0], ['e', 3.4, -2, 0, 1.6, .6, 0]]]
]
const R0 = 9, Q0 = 20        // radius the stones are made with; metres of one unit in the file
// places on the turf (up = true) or at its broken edge, spread evenly over the area: [x, y, z, nx, ny, nz]
function spots(g,k,up) {
  const p = g.attributes.position, n = g.attributes.normal, c = g.attributes.aC, I = (g.attributes.i1 || g.index).array, L = [], w = []; let sum = 0; const a = new T.Vector3, b = new T.Vector3, d = new T.Vector3
  for (let i = 0;i < I.length;i += 3) { const s = (c.getZ(I[i])+c.getZ(I[i+1])+c.getZ(I[i+2]))/3, ny = (n.getY(I[i])+n.getY(I[i+1])+n.getY(I[i+2]))/3; a.fromBufferAttribute(p, I[i]); if (up ? s < .6 || ny < .45 : s < .1 || ny > .5 || ny < -.5) continue; b.fromBufferAttribute(p, I[i+1]).sub(a); d.fromBufferAttribute(p, I[i+2]).sub(a); sum += b.cross(d).length()*.5; L.push(I[i], I[i+1], I[i+2]); w.push(sum) }
  const area = sum*k*k; return {area, get(R) { const q = R()*sum; let l = 0, h = w.length-1; while (l < h) { const m = l+h >> 1; if (w[m] < q) l = m+1; else h = m } let u = R(), v = R(); if (u+v > 1) { u = 1-u; v = 1-v } const o = [0,0,0,0,0,0], W = [1-u-v, u, v]; for (let j = 0;j < 3;j++) { const i = L[l*3+j]; o[0] += p.getX(i)*k*W[j]; o[1] += p.getY(i)*k*W[j]; o[2] += p.getZ(i)*k*W[j]; o[3] += n.getX(i)*W[j]; o[4] += n.getY(i)*W[j]; o[5] += n.getZ(i)*W[j] } return o }}
}
// tufts of grass on top and over the edge; roots that hang out of the broken sides
function grass(top,rad,R) {
  const P = [], C = [], I = []
  for (let k = 0, n = Math.round(Math.min(2600, 18*top.area));k < n;k++) { let [x,y,z] = top.get(R); y -= .03; if (pn(x*.9, 3, z*.9) < -.22+.3*R()) continue; const tone = R(), hgt = .20+.55*R()*R(), m = 9+Math.floor(R()*8)
    for (let b = 0;b < m;b++) { const a = R()*6.283, l = hgt*(.6+.7*R()), out = .25+.75*R(), w = .008+.010*R(), dx = Math.cos(a), dz = Math.sin(a), b0 = P.length/3, sx = -dz*w, sz = dx*w, bx = x+dx*.05*R(), bz = z+dz*.05*R(), dry = R() < .25 ? 1 : 0; for (let q = 0;q < 3;q++) { const f = q/2, r = l*out*f*f, h = l*(f-.42*out*f*f), e = 1-f*.92; P.push(bx+dx*r+sx*e, y+h, bz+dz*r+sz*e, bx+dx*r-sx*e, y+h, bz+dz*r-sz*e); for (let u = 0;u < 2;u++) C.push(.25+.75*f, tone, dry, f*f*hgt*2) } for (let q = 0;q < 2;q++) I.push(b0+q*2, b0+q*2+1, b0+q*2+2, b0+q*2+1, b0+q*2+3, b0+q*2+2) } }
  const g = new T.BufferGeometry; g.setAttribute('position', new T.Float32BufferAttribute(P, 3)); g.setAttribute('aC', new T.Float32BufferAttribute(C, 4)); g.setAttribute('uv', new T.Float32BufferAttribute(new Float32Array(P.length/3*2), 2)); g.setIndex(I); g.computeVertexNormals(); return g
}
function roots(edge,rad,R) {
  const P = [], C = [], U = [], I = []
  for (let k = 0, n = Math.round(16+rad*7);k < n;k++) { const o = edge.get(R); let p = [o[0]-o[3]*.05, o[1]-.03, o[2]-o[5]*.05]; const a = Math.atan2(o[5], o[3]), L = (.5+1.9*R()*R())*(.6+rad*.13), r0 = .012+.034*R()*R(), m = 14, id = R(), out = .25+.5*R(); let d = [Math.cos(a), .1, Math.sin(a)]; const b0 = P.length/3, ns = 6
    for (let q = 0;q <= m;q++) { const f = q/m, r = r0*(1-f*.9); const s = [-Math.sin(a), 0, Math.cos(a)], t = [Math.cos(a)*.6, .8, Math.sin(a)*.6]; for (let u = 0;u <= ns;u++) { const w = u/ns*6.283; P.push(p[0]+(s[0]*Math.cos(w)+t[0]*Math.sin(w))*r, p[1]+t[1]*Math.sin(w)*r*.5, p[2]+(s[2]*Math.cos(w)+t[2]*Math.sin(w))*r); C.push(.8, Math.sqrt(r/.5), id, f*.4); U.push(u/ns*.3, f*L) }
      const st = L/m; d = [d[0]*(1-.25)+Math.cos(a)*out*.05+(pn(q*.4+k*9, 1, 2))*.35, d[1]*.7-.38, d[2]*.75+Math.sin(a)*out*.05+(pn(q*.4+k*9, 5, 7))*.35]; const l = Math.hypot(...d); p = [p[0]+d[0]/l*st, p[1]+d[1]/l*st, p[2]+d[2]/l*st] }
    for (let q = 0;q < m;q++) for (let u = 0;u < ns;u++) { const A = b0+q*(ns+1)+u, B = A+ns+1; I.push(A, B, A+1, A+1, B, B+1) } }
  const g = new T.BufferGeometry; g.setAttribute('position', new T.Float32BufferAttribute(P, 3)); g.setAttribute('aC', new T.Float32BufferAttribute(C, 4)); g.setAttribute('uv', new T.Float32BufferAttribute(U, 2)); g.setIndex(I); g.computeVertexNormals(); return g
}
// petals that let go of the crowns and sail away with the wind, a pure function of time. aI = start place + own number
const FALL = `vec3 sail(float T,float h){float L=8.+6.*fract(h*7.7),t=(fract(T/L+h*31.)-.02)*L;t=max(t,0.);vec2 wd=normalize(uWind.xy);float a=h*40.+t*(1.1+fract(h*17.));return vec3(wd.x*t*(1.1+.9*fract(h*5.))+.45*sin(a),-(.55+.5*fract(h*13.))*t+.18*sin(a*2.1),wd.y*t*(1.1+.9*fract(h*5.))+.45*cos(a*.9));}
mat3 rx(vec3 a,float g){float s=sin(g),c=cos(g),k=1.-c;return mat3(c+a.x*a.x*k,a.x*a.y*k+a.z*s,a.x*a.z*k-a.y*s,a.x*a.y*k-a.z*s,c+a.y*a.y*k,a.y*a.z*k+a.x*s,a.x*a.z*k+a.y*s,a.y*a.z*k-a.x*s,c+a.z*a.z*k);}`
function falling(crowns,R,n=160) {
  const b = petalGeo(1, 5), g = new T.InstancedBufferGeometry, a = new Float32Array(n*4); for (const k in b.attributes) g.setAttribute(k, b.attributes[k]); g.setIndex(b.index)
  for (let i = 0;i < n;i++) { const d = crowns[Math.floor(R()*crowns.length)], o = Math.floor(R()*d.length/12)*12; a[i*4] = d[o]; a[i*4+1] = d[o+1]; a[i*4+2] = d[o+2]; a[i*4+3] = R() }
  g.setAttribute('aQ', new T.InstancedBufferAttribute(a, 4)); g.instanceCount = n
  const m = mat({name:'isle petals', color:true, side:T.DoubleSide, vdecl:'in vec4 aQ;'+FALL, wvert:`float h_=aQ.w;vec3 ax=normalize(vec3(h11(h_*91.)-.5,h11(h_*57.)-.5,h11(h_*23.)-.5)+1e-3);mat3 zR=rx(ax,uT*(2.+4.*fract(h_*9.))+h_*50.);vec3 e_=zR*(position*(1.25+.6*fract(h_*3.)));w=aQ.xyz+e_+sail(uT,h_)+vec3(0.,uMM[3].y,0.);wp=aQ.xyz+e_+sail(uT-.016,h_)+vec3(0.,uMM[3].y,0.);vN=zR*normal;`,
    frag:'alb=vC.rgb;tr=alb*vec3(1.,.6,.7)*.62;ro=.6;'})
  const o = new T.Mesh(g, m); o.frustumCulled = false; o.userData.casc = 1; return o
}
export async function isles(ctx) {
  const [A,B,C,M,Mn] = await ctx.texs('rock/a_n','rock/b_n','rock/c_n','rock/g_c','rock/g_n'), need = [...new Set(ISLES.flatMap(i => i[7].map(t => t[0])))]
  const S = Object.fromEntries(await Promise.all(need.map(async n => [n, await ctx.bin('trees/'+n)]))), wm = await woodMat(ctx), group = new T.Group, R = rng(77), list = [], ST = Object.fromEntries(await Promise.all(['i0','i1'].map(async n => { const b = await ctx.bin('skyroad/'+n), q = Object.values(b)[0]; const G = [q.index, q.attributes.i1, q.attributes.i2].map(i => { const h = new T.BufferGeometry; h.index = new T.BufferAttribute(i.array, 1); for (const a of ['position','normal','aC']) h.setAttribute(a, q.attributes[a]); h.boundingSphere = q.boundingSphere; h.boundingBox = q.boundingBox; return h }); return [n, {q, G}] })))
  const rm = mat({name:'isle', decl:DECL, color:true, uni:{tA:val(A), tB:val(B), tC:val(C), tG:val(M), tGn:val(Mn), uWet:val(new T.Vector4(1e6, 1e6, 1, 2)), uMoss:val(0)}, frag:FRAG.replace('ms=max(ms,soil*.96);', 'ms=max(ms*.10,soil*.96);').replace('vec3(.36,.31,.10)', 'vec3(.29,.28,.25)').replace('PLACE', `vO*${Q0}.`).replace('dFdx(vP)', `dFdx(vO)*${Q0}.`).replace('dFdy(vP)', `dFdy(vO)*${Q0}.`)}), Y = new T.Vector3(0, 1, 0)
  const gm = mat({name:'isle grass', color:true, side:T.DoubleSide, vdecl:WIND, wvert:'{vec3 dw=sway(w,vC.w)*1.6;w+=dw;wp+=dw;}', frag:`float h=vC.x;${REAL ? 'vec3 c=mix(vec3(.046,.054,.022),vec3(.112,.112,.048),vC.y);c=mix(c,vec3(.270,.222,.135),min(vC.z*.8+.35*step(.62,vC.y),1.));alb=c*(.35+.9*h);tr=alb*vec3(1.,.95,.5)*.35*h;ro=.9;' : 'vec3 c=mix(vec3(.055,.100,.014),vec3(.150,.185,.032),vC.y);c=mix(c,vec3(.26,.21,.09),vC.z*.7);alb=c*(.35+.9*h);tr=alb*vec3(1.2,1.25,.5)*.8*h;ro=.6;'}N=normalize(G+vec3(0.,1.1,0.));ao=.45+.55*h;`})
  for (const [x,y,z,rad,sto,seed,S0,trees] of ISLES) { const k = rad/R0*Q0, st = ST[sto], top = spots(st.q, k, true), edge = spots(st.q, k, false)
    const g = new T.Group; g.position.set(0, -60, 0); const rock = new T.Mesh(st.G[1], rm); rock.position.set(x, y, z); rock.scale.setScalar(k); rock.userData.casc = 5; g.add(rock); for (const [q,m] of [[grass(top, rad, R), gm], [roots(edge, rad, R), wm]]) { const o = new T.Mesh(q, m); o.position.copy(rock.position); o.userData.casc = m === gm ? 1 : 3; if (m === gm) rock.lawn = q; g.add(o) } const pos = st.q.attributes.position, soil = st.q.attributes.aC, groups = []
    for (const [id,dx,dz,turn,size,tint,near] of trees) {
      let gy = -1e9; for (let i = 0;i < pos.count;i++) if (soil.getZ(i) > .5 && Math.hypot(pos.getX(i)*k-dx, pos.getZ(i)*k-dz) < .35+rad*.03) gy = Math.max(gy, pos.getY(i)*k); if (gy < -1e8) gy = 0
      const M = new T.Matrix4().compose(new T.Vector3(x+dx, y+gy+.05*size, z+dz), new T.Quaternion().setFromAxisAngle(Y, turn*Math.PI/180), new T.Vector3(size, size, size)), t = S[id], w = new T.Mesh(near ? t.wood0 : t.wood1, wm); w.matrixAutoUpdate = false; w.matrix.copy(M); g.add(w)
      const Q = t.bloom.attributes, n = Q.position.count, P = Q.position.array, D = Q.d.array, E = Q.e.array, o = new Float32Array(n*12), v = new T.Vector3, r3 = new T.Matrix3().setFromMatrix4(M)
      for (let i = 0;i < n;i++) { v.set(P[i*3], P[i*3+1], P[i*3+2]).applyMatrix4(M); o[i*12] = v.x; o[i*12+1] = v.y; o[i*12+2] = v.z; o[i*12+3] = D[i*4+3]*Math.sqrt(size); v.set(D[i*4], D[i*4+1], D[i*4+2]).applyMatrix3(r3).normalize(); o[i*12+4] = v.x; o[i*12+5] = v.y; o[i*12+6] = v.z; o[i*12+7] = R()*6.283; o[i*12+9] = E[i*2]; o[i*12+10] = tint-.10+(R()-.5)*.35; o[i*12+11] = E[i*2+1] }
      groups.push({data:o})
    }
    const bloom = new Blossoms(ctx, {groups, thin:34}); g.add(bloom.group); g.add(falling(groups.map(q => q.data), R, Math.round(26*rad**.7))); group.add(g); list.push({g, rock, G:st.G, rad, bloom, S0, seed, p:new T.Vector3(x, y, z)})
  }
  return {group, list, update(t,S) { for (const i of list) { const k = (S-i.S0)/44; i.g.visible = k > 0 && S < 790; if (!i.g.visible) continue; const q = clamp(k, 0, 1), old = i.S0 === RISE0, e = old ? 1+RISE(S)/DEEP : 1-(1-q)**3; i.g.position.y = old ? RISE(S)+.45*Math.sin(t*.55+i.seed)*e*e : -58*(1-e)+.45*Math.sin(t*.55+i.seed)*e+1.2*Math.sin(q*Math.PI)*q; const d = ctx.cam.position.distanceTo(i.p)-i.rad; i.rock.geometry = i.G[d < 14 ? 0 : d < 70 ? 1 : 2]; const N = i.rock.lawn.index.count; i.rock.lawn.setDrawRange(0, Math.floor(N/12*clamp(18/(d+6), .28, 1))*12); i.bloom.update(ctx.cam) } }}
}
