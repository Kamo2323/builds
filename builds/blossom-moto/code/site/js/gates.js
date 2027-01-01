// THE RED GATES of K.GATES. roof 0 = simple ones that stand in a row, roof 1 = big ones with a curved black top beam. Every gate is one instance of two meshes (wood, stone), near and far version.
// Axes of a gate: x across the road, y up, z along the road (the rider comes from +z). y = 0 is the paving at the higher side.
// skyroad.js takes single pillars, beams and stones from beamParts(ctx).
import * as T from 'three'
import * as K from './track.js'
import {mat} from './core.js'
import {REAL} from './look.js'
import {pn,rng,Buf,hewn,block,rockMat,MORE} from './road.js'
import {build as roadside} from './roadside.js'
const mix = K.mix, sm = K.sm, cl = K.clamp, TILE = 1.5
// vertex colour aC of wood: r = paint (0 red, 1 black), g = end of a beam where you see the rings, b = worn edge, a = light that reaches corners
class Wood extends Buf {
  v(x,y,z,u,w,c) { this.p.push(x, y, z); this.uv.push(u, w); this.c.push(c[0]*255, c[1]*255, c[2]*255, (c[3] ?? 1)*255); return this.n++ }
  // turned body along y. R(y01) = radius, axis(y01) = [x,z] of its middle, na x ny points
  turn(y0,y1,R,axis,na,ny,{black=0,seed=0,uoff=0,capTop=0,bump=.0035,wear=null,tiles=1,cyl=0,inn=0}={}) {
    const st = this.n
    for (let j = 0;j <= ny;j++) { const f = j/ny, y = mix(y0, y1, f), r = R(f), [ax,az] = axis(f); for (let i = 0;i <= na;i++) { const a = i/na*2*Math.PI, c = Math.cos(a), s = Math.sin(a), d = r+bump*(pn(c*1.3+seed, s*1.3, y*.5)*1.6+pn(c*4+seed, s*4, y*.8)*.9+pn(c*11, s*11+seed, y*1.5)*.35); this.v(ax+c*d, y, az-s*d, i/na*tiles+uoff, y/TILE+seed*.37, [black, 0, wear ? wear(f) : 0, 1-cyl*(.35*s*s+(inn ? c*inn > 0 ? .10 : 1.25 : 1)*c*c*c*c)]) } }
    for (let j = 0;j < ny;j++) for (let i = 0;i < na;i++) { const a = st+j*(na+1)+i, b = a+na+1; this.i.push(a, a+1, b+1, a, b+1, b) }
    if (capTop) { const [ax,az] = axis(1), m = this.v(ax, y1, az, .5, .5, [black, 1, 0]), r = R(1), s0 = this.n; for (let i = 0;i <= na;i++) { const a = i/na*2*Math.PI; this.v(ax+Math.cos(a)*r, y1, az-Math.sin(a)*r, .5+Math.cos(a)*r/TILE, .5+Math.sin(a)*r/TILE, [black, 1, .6]) } for (let i = 0;i < na;i++) this.i.push(m, s0+i, s0+i+1) }
  }
  // squared beam along x from x0 to x1. mid(x) = [y,z] of its middle, size(x) = [height, depth], slant = the ends lean out at the top by this many metres; round = edge radius
  beam(x0,x1,mid,size,nx,{black=0,seed=0,round=.014,slant=0,q=3,bump=.0025,ends=1,upright=0}={}) {
    const ring = []; const side = (n,f) => { for (let i = 0;i < n;i++) ring.push(f(i/n)) }                 // ring points as [y -1..1, z -1..1, corner 0..1], counter clockwise seen from +x
    const prof = (h,d) => { ring.length = 0; const a = h/2, b = d/2, r = Math.min(round, a*.45, b*.45), ay = a-r, bz = b-r, cr = (cy,cz,a0) => { for (let k = 0;k <= 2;k++) { const t = a0+k/2*Math.PI/2; ring.push([cy+Math.sin(t)*r, cz+Math.cos(t)*r, 1]) } }, ln = (y0,z0,y1,z1) => { for (let k = 1;k < q;k++) { const f = k/q, e = Math.min(f, 1-f); ring.push([mix(y0, y1, f), mix(z0, z1, f), Math.max(0, 1-e*6)]) } }
      cr(-ay, bz, -Math.PI/2); ln(-ay, b, ay, b); cr(ay, bz, 0); ln(a, bz, a, -bz); cr(ay, -bz, Math.PI/2); ln(ay, -b, -ay, -b); cr(-ay, -bz, Math.PI); ln(-a, -bz, -a, bz); return ring }
    const st = this.n; let m = 0
    for (let j = 0;j <= nx;j++) { const f = j/nx, x = mix(x0, x1, f), [my,mz] = mid(x), [h,d] = size(x), P = prof(h, d); m = P.length+1; let per = 0; const e = (f*2-1)*slant*(f < .04 || f > .96 || 1)
      for (let k = 0;k < m;k++) { const p = P[k%P.length], o = P[(k+P.length-1)%P.length]; if (k) per += Math.hypot(p[0]-o[0], p[1]-o[1]); const w = bump*(pn(x*.9+seed, p[0]*3, p[1]*3+seed)*1.2+pn(x*2.5+seed, p[0]*9, p[1]*9)*.8), nl = Math.hypot(p[0], p[1]) || 1, sx = x+e*(p[0]/h+.5)*Math.abs(f*2-1)**6, chip = p[2]*Math.max(0, pn(x*5+seed*3, p[0]*7, p[1]*7)-.28)*.030
        const y = my+p[0]+p[0]/nl*(w-chip), z = mz+p[1]+p[1]/nl*(w-chip); if (upright) this.v(y, sx, z, per/TILE+seed*.31, x/TILE+seed*.71, [black, 0, p[2]]); else this.v(sx, y, z, per/TILE+seed*.31, x/TILE+seed*.71, [black, .25, p[2]]) } }
    for (let j = 0;j < nx;j++) for (let k = 0;k < m-1;k++) { const a = st+j*m+k, b = a+m; if (upright) this.i.push(a, b+1, b, a, a+1, b+1); else this.i.push(a, b, b+1, a, b+1, a+1) }
    if (ends) for (const j of [0, nx]) { const s0 = st+j*m, id = []; let cx = 0, cy = 0, cz = 0; for (let k = 0;k < m-1;k++) { const o = (s0+k)*3, x = this.p[o], y = this.p[o+1], z = this.p[o+2]; cx += x; cy += y; cz += z; id.push([x, y, z]) } cx /= m-1; cy /= m-1; cz /= m-1; const u = upright ? (x,y) => [(x-cx)/TILE+.3, 0] : null; const c = this.v(cx, cy, cz, .5, .5, [black, 1, 0]), q0 = this.n; for (const [x,y,z] of id) this.v(x, y, z, .5+(z-cz)/TILE, .5+(upright ? x-cx : y-cy)/TILE, [black, 1, .5]); for (let k = 0;k < m-1;k++) { const a = q0+k, b = q0+(k+1)%(m-1), fl = (j === 0) !== !!upright; if (fl) this.i.push(c, b, a); else this.i.push(c, a, b) } }
  }
}
// stones merge into one mesh: blocks scaled and placed. aC: seed, moss, tone
class Stone extends Buf { put(g,x,y,z,ry,c,top,tap=0,fn=null) { const p = g.attributes.position.array, u = g.attributes.uv.array, b = this.n, cs = Math.cos(ry), sn = Math.sin(ry); for (let i = 0;i < p.length/3;i++) { let Y = p[i*3+1]+y, k = 1+tap*(1-cl(Y/top, 0, 1)), X = p[i*3]*k, Z = p[i*3+2]*k; if (fn) [X,Y,Z] = fn(X, Y, Z); this.p.push(x+X*cs+Z*sn, Y, z-X*sn+Z*cs); this.uv.push(u[i*2], u[i*2+1])
  const m = c[1]+.42*(1-sm(.0, .17, Y))+.22*sm(top-.05, top, Y)*sm(.24, .36, Math.hypot(X, Z)); this.c.push(c[0]*255, Math.min(1, m)*255, c[2]*255, 255) } for (const i of g.index.array) this.i.push(i+b); this.n += p.length/3 } }
const LEAN = .082                                                        // how much the pillars lean inwards (m per m)
export const BASE = {0:[.68,.29], 1:[1.06,.30,.80,.66]}                   // stone feet: width, height above the paving (big gates: plinth, then a tall block)
function gate(roof,g,hi) {
  const W = new Wood, S = new Stone, {hw,hgt,r} = g, na = hi ? 64 : 20, ny = hi ? 36 : 8, foot = roof ? BASE[1][1]+BASE[1][3] : BASE[0][1], q = hi ? 4 : 2, L = hi ? 1 : .25, nx = n => Math.max(2, Math.round(n*L))
  const topY = roof ? hgt+1.06 : hgt+.72, ax = (sd,y) => sd*(hw-(roof ? LEAN : .125)*(y-foot))                       // pillar axis
  for (const sd of [-1, 1]) {
    const sl = roof ? 0 : .57                                              // the black foot of the simple gates
    const y0 = foot+(roof ? -.03 : sl-.02), Rp = y => r*mix(1.05, .88, (y-foot)/(topY-foot))
    W.turn(y0, topY, f => Rp(mix(y0, topY, f)), f => [ax(sd, mix(y0, topY, f)), 0], na, ny, {cyl:.52, inn:-sd, seed:sd*3.1+7+roof*5, uoff:sd > 0 ? .41 : 0})
    if (!roof) { const rb = r*1.075; W.turn(foot-.03, foot+sl, f => rb*mix(1.03, 1, f)-(f > .985 ? .007 : 0), f => [ax(sd, mix(foot-.03, foot+sl, f)), 0], na, hi ? 22 : 4, {cyl:.46, inn:-sd, black:1, seed:sd*2.3+17, bump:.006, wear:f => f > .96 ? 1 : f < .05 ? .6 : 0}); W.turn(foot+sl-.004, foot+sl+.020, f => rb*1.012-.005-.030*f*f*f, () => [ax(sd, foot+sl), 0], na, hi ? 5 : 1, {cyl:.3, black:1, seed:sd*2.3+17, bump:.004, wear:() => 1, capTop:1}) }
    else { W.turn(topY-.20, topY+.005, f => r*1.24-(f < .06 || f > .94 ? .014 : 0), f => [ax(sd, topY-.1), 0], na, hi ? 14 : 2, {seed:sd+31, wear:f => f > .9 || f < .1 ? 1 : 0, capTop:1}); W.turn(topY-.20, topY-.19, f => mix(r*.9, r*1.225, f), f => [ax(sd, topY-.1), 0], na, 1, {seed:sd+3}) }
    // stone feet
    const st = hi ? .034 : .4, few = hi ? 0 : 1, [bw,bh,tw,th] = BASE[roof]
    if (roof) {   // an old base: a broad sill with broken corners, on it a block that swells like a belly, with a groove cut round its neck; field stones and moss lie against it, so that no straight line meets the paving
      const o = sd*7.3, full = bh+th, dp = hw > 3.2 ? 1.5 : .62
      S.put(hewn(61+sd, [bw, bh+dp, bw], st, {few, bev:.040, amp:.015, chip:.20}), sd*hw, (bh-dp)/2, 0, .035*sd, [.3+.2*sd, .55, .45], bh, 0, (x,y,z) => [x, y+(y > bh*.5 ? pn(x*1.9+o, z*1.9)*.022 : 0), z])
      const belly = y => { const f = cl((y-bh)/th, 0, 1), g = (y-(full-.105))/.020; return (1.13+.10*Math.sin(Math.min(1, f*1.25)*Math.PI*.80)-.20*f*f)*(1-.030*Math.exp(-g*g)) }, H2 = tw/2
      S.put(hewn(71+sd, [tw, th+.05, tw], hi ? .026 : st, {few, bev:.030, amp:.010, chip:.085}), sd*hw, bh+(th-.05)/2, 0, -.05*sd, [.6+.2*sd, .34, .55], full, 0, (x,y,z) => { const m = Math.max(Math.abs(x), Math.abs(z)) || 1, e = Math.hypot(x, z), r = mix(1, m/(e || 1)*1.19, sm(H2*.9, H2*1.38, e)), k = belly(y)*Math.min(1, r); return [x*k, y, z*k] })
      const Q = rng(sd > 0 ? 88 : 47); if (hi) for (let k = 0;k < 11;k++) { const side = k%4, f = (Q()*2-1)*.52, d = bw/2+.02+.05*Q(), [x,z] = side === 0 ? [f, d] : side === 1 ? [d, f] : side === 2 ? [f, -d] : [-d, f], w = .10+.24*Q()**1.6, h = w*(.45+.3*Q()), inner = x*sd < -bw*.45; S.put(block(620+k+(sd > 0 ? 20 : 0), 9, {pow:2.7, amp:.12, cuts:7, near:.32, far:.48}).scale(w*1.25, h*(inner ? .6 : 1), w), sd*hw+x, h*.16, z, Q()*6.28, [Q(), .55+.5*Q(), .25+.6*Q()], bh) }
      if (hi) for (let k = 0;k < 7;k++) { const a = Q()*6.28, d = bw*.5, x = cl(Math.cos(a)*.8, -d, d), z = cl(Math.sin(a)*.8, -d, d), w = .10+.13*Q(); S.put(block(660+k, 7, {pow:2.2, amp:.10, cuts:0}).scale(w*1.5, w*.42, w*1.5), sd*hw+x*.93, bh-.005, z*.93, Q()*6.28, [Q(), 1, .3], .01) }
    }
    else if (r > .3) S.put(hewn(85+sd*2, [r*2.8, bh+1.05, r*2.8], st, {few, bev:.050, amp:.018, chip:.21}), sd*hw, (bh-1.05)/2, 0, .06*sd, [.4+.3*sd, .78, .55], bh, .20)      // wide gates: the ground beside the road lies up to 70 cm lower
    else S.put(hewn(81+sd*2, [bw, bh+.40, bw], st, {few, bev:.020, amp:.0065, chip:.075}), sd*hw, (bh-.40)/2, 0, .045*sd, [.4+.3*sd, .76, .60], bh, .20)
  }
  const c = () => 0
  if (!roof) {
    const ny0 = hgt+.115, uy = hgt+.78, uw = hw+.62
    W.beam(-hw-.50, hw+.50, x => [ny0, 0], () => [.23, .135], nx(64), {seed:2.2, q})                                                                        // tie beam through both pillars
    W.beam(-uw, uw, x => [uy+.03*(x/uw)**2, 0], () => [.27, .30], nx(64), {seed:5.7, q, slant:.05, round:.018})                                               // top beam
    W.beam(-uw-.07, uw+.07, x => [uy+.165+.03*(x/uw)**2, 0], () => [.055, .40], nx(48), {seed:8.7, q, slant:.02, black:1, round:.01})                          // thin cover board
    W.beam(hgt+.23, uy-.13, () => [0, 0], () => [.34, .15], 3, {seed:4.4, q, upright:1, round:.01})                                                          // short post in the middle
    for (const sd of [-1, 1]) for (const o of [-1, 1]) { const xp = ax(sd, hgt+.25)+o*(r*.9+.085); W.beam(xp-.105, xp+.105, x => [hgt+.262+.012*(x-xp)*-o/.1, 0], x => [.065+.035*(x-xp)*-o/.1, .11], 2, {seed:sd*3+o, q:2, round:.008}) }        // wedges
  } else {
    const ny0 = hgt+.16, uw = hw+1.42, cu = x => .50*Math.abs(x/uw)**2.6, uy = topY+.175
    W.beam(-hw-.98, hw+.98, x => [ny0, 0], () => [.32, .19], nx(72), {seed:3.3, q, round:.018})
    W.beam(-uw+.10, uw-.10, x => [uy+cu(x)*.9, 0], x => [.35+.05*Math.abs(x/uw)**3, .40], nx(96), {seed:6.1, q, slant:.12, round:.02})
    W.beam(-uw, uw, x => [uy+.255+cu(x)*1.0, 0], x => [.17+.07*Math.abs(x/uw)**3, .56], nx(96), {seed:9.4, q, slant:.10, black:1, round:.03})
    W.beam(-uw-.02, uw+.02, x => [uy+.365+cu(x)*1.04, 0], x => [.085, .74], nx(96), {seed:12.4, q, slant:.05, black:1, round:.022})
    W.beam(hgt+.32, uy-.17, () => [0, 0], () => [.50, .20], 4, {seed:4.1, q, upright:1})
    for (const sd of [-1, 1]) for (const o of [-1, 1]) { const xp = ax(sd, hgt+.36)+o*(r*.9+.13); W.beam(xp-.15, xp+.15, x => [hgt+.365+.018*(x-xp)*-o/.15, 0], x => [.09+.05*(x-xp)*-o/.15, .15], 2, {seed:sd*3+o, q:2, round:.01}) }
  }
  return {wood:W.mesh(), stone:S.mesh()}
}
// ---- lacquer that has lived a hundred years, in layers: grey wood, dark primer, vermilion. vI: seed, age 0..1, -, 10 + height of the post (0 = big gate or other)
// Everything runs along the grain: L = place in metres, y along the post or the beam (vC.g = .25 marks a beam), the lean of the post taken out so that no line drifts round it.
let paintT = null
// what passes close to the lens at the edge of the picture (a post that flashes by) is out of focus and a third darker. Film only: every step of a picture sees it a little beside its place
const SOFTV = 'uniform float uSub,uFm;out float vNr;', SOFT = `
#ifndef DEPTH
{vec4 c_=uVP*vec4(w,1.);float d_=distance(w,uCam);vNr=(1.-smoothstep(3.4,5.8,d_))*(c_.w<.3?1.:smoothstep(.52,.92,abs(c_.x/c_.w)));if(uFm>.5){float a_=uSub*2.39996,r_=sqrt(fract(uSub*.7548777+.5))*.030*vNr;vec3 F_=normalize(w-uCam),X_=normalize(cross(F_,vec3(0.,1.,0.)));vec3 o_=(X_*cos(a_)+cross(X_,F_)*sin(a_))*r_;w+=o_;wp+=o_;}}
#else
vNr=0.;
#endif
`, NEAR_ = 'alb*=mix(1.,mix(.50,.26,1.-smoothstep(1.5,2.7,distance(vP,uCam))),vNr);alb=mix(alb,vec3(dot(alb,vec3(.45,.45,.10))),.42*vNr);ro=mix(ro,.9,vNr);'
// look b: water that ran down from the beams, dust on everything that lies open, mud thrown up at the feet, pale knocks where things leaned on the post
const REALP = `{float dn=hor?vO.z*0.+n2(vec2(vO.x*26.+vI.x*40.,vO.y*1.6))*.6+n2(vec2(vO.x*9.+vI.x*17.,vO.y*.9))*.4:n3(vec3(L.x*24.,L.y*.55,L.z*24.)+61.)*.62+n3(L*vec3(8.,.22,8.)+33.)*.38;
float und=post*smoothstep(hi*.38,hi*.95,y)*(1.-smoothstep(hi*1.02,hi*1.1,y)),drip=smoothstep(.50,.70,dn+.10*und)*mix(.40,1.,und)*(1.-up);if(hor)drip*=.75;
alb=mix(alb,alb*mix(vec3(.34,.30,.30),vec3(.20,.19,.18),blk),drip*.66);                                  // soot and rust of old rain
float grey_=smoothstep(.40,.72,b*.5+s1*.3+f3*.2)*(1.-drip);alb=mix(alb,mix(vec3(dot(alb,vec3(.35,.5,.15))),vec3(.235,.205,.180),.35),grey_*(.16+.50*up+.22*wthr));
float low=post*(1.-smoothstep(.15,1.35,y-.15+(a-.5)*.9)),mud=low*smoothstep(.38,.66,d*.45+b*.35+fl*.2);alb=mix(alb,mix(vec3(.120,.092,.064),vec3(.255,.205,.150),f3),mud*mix(.50,.62,blk));
float knock=post*(1.-blk)*smoothstep(1.9,1.0,y)*smoothstep(.60,.66,n3(L*vec3(9.,2.6,9.)+120.)*.6+s2*.25+f4*.15);alb=mix(alb,wo*.9,knock*.8);alb=mix(alb,vec3(.20,.175,.145),up*blk*smoothstep(.35,.65,b)*.6);}
`
export async function paintMat(ctx,o={}) {
  const u = await (paintT ||= ctx.texs('road/paint_c', 'road/paint_n').then(([c,n]) => ({tC:{value:c}, tN:{value:n}})))
  return mat({name:'paint', color:true, shroud:o.shroud || null, uni:{...u, ...o.uni}, vert:o.vert || '', wvert:(o.wvert || '')+(o.soft ? SOFT : '\nvNr=0.;'), vdecl:(o.vdecl || '')+SOFTV, decl:`in float vNr;uniform sampler2D tC,tN;
// drying cracks along the grain: straight, thin, pointed at both ends. p = x across (n cells per 1.0), y along in cells of one crack; m = metres per cell across, w = half width in metres, px = metres per pixel, much = share of cells that have one. x = 1 in the crack, y = 1 close beside it
vec2 crack(vec2 p,float n,float m,float w,float px,float much,float sd){float x=p.x*n,v=0.,b=0.;for(int i=-1;i<=1;i++){float c=floor(x)+float(i),id=mod(c,n)+sd,y=p.y+h11(id*1.7+3.)*9.,r=floor(y),f=y-r;vec2 h=h22(vec2(id,r));if(h21(vec2(id+.5,r+9.))>much)continue;float a=h.x*.35,e=.62+h.y*.36,t=sat((f-a)/(e-a));if(t<=0.||t>=1.)continue;
float k=pow(4.*t*(1.-t),.6)*(.45+.75*h21(vec2(r,id))),q=c+.5+(h.y-.5)*.8+(n2(vec2(y*7.,id))-.5)*.16+(n2(vec2(y*31.,id+5.))-.5)*.05,d=abs(x-q)*m,g=w*k,l=max(g,px*.6);v=max(v,(1.-smoothstep(l*.5,l*1.3,d))*min(1.,g/l*1.2));b=max(b,(1.-smoothstep(g,g+.018*k,d))*k);}return vec2(v,b);}`, frag:`
vec2 q=vU+vec2(floor(vI.x*8.)*.25*step(.5,1.-vC.g),vI.x*5.3);vec4 c=texture(tC,q),m=texture(tN,q);float cav=m.a,tone=m.b,blk=vC.r,px=length(fwidth(vO))*.7;bool hor=vC.g>.12&&vC.g<.5;
vec3 L=hor?vO.yxz:vO;if(!hor&&abs(vO.x)>1.2)L.x+=sign(vO.x)*(vI.w>5.?.125:.082)*vO.y;L+=vI.x*vec3(17.,5.,9.);
float hi=vI.w>5.?vI.w-10.:5.6,y=vO.y,a=n3(L*vec3(1.5,.75,1.5)),b=n3(L*vec3(4.2,1.5,4.2)+7.),s1=n3(L*vec3(13.,.60,13.)+19.),s2=n3(L*vec3(41.,1.7,41.)),s3=n3(L*vec3(118.,5.5,118.)),d=n3(L*vec3(30.,11.,30.)+5.),fl=n3(L*vec3(74.,38.,74.)),f3=texture(tC,q*vec2(2.7,1.9)+.31).a,f4=texture(tC,q*vec2(5.3,2.6)+.67).a;
float fS=1.-smoothstep(.0035,.011,px),post=step(1.2,abs(vO.x))*float(!hor),up=sat(G.y),wthr=sat(dot(G,normalize(vec3(-.55,.1,-.6)))),foot=post*(1.-smoothstep(.0,.62,y-.87))*(1.-blk),head=post*smoothstep(hi*.60,hi*.97,y)*(1.-smoothstep(hi*1.02,hi*1.1,y));
// drying cracks: a few long open ones, many fine ones where the lacquer is old
vec2 cu=vec2(fract(vU.x),(hor?vO.x:vO.y));float cs=floor(vI.x*97.)+(post>.5?step(0.,vO.x)*31.:7.);vec2 k1=crack(cu*vec2(1.,.62),11.,.155,.0030,px,.50,cs),k2=crack(cu*vec2(1.,1.5)+vec2(0.,3.3),34.,.050,.0011,px,.16+.55*smoothstep(.45,.62,b*.6+a*.4),cs+50.);float cr=sat(k1.x+k2.x*.75);
// where it has gone: patches drawn out along the grain, both sides of an open crack, edges, the foot above the sleeve
float wear=a*.62+b*.46+(s1-.5)*.40+(vI.y-.5)*.34+vC.b*.34+foot*.30*(.45+s1)+wthr*.06+up*.14+k1.y*.20*smoothstep(.42,.6,b);${REAL ? 'wear+=.035+wthr*.15+up*.16+foot*.10-.10*head*(1.-wthr);' : ''}
float F=(f3-.5)*.26+(f4-.5)*.26+(s2-.5)*.34+(s3-.5)*.16*fS+(d-.5)*.20+(fl-.5)*.20*fS+(c.a-.5)*.30,T=wear+F*.62;
float bare=smoothstep(.885,.905,T),prim=smoothstep(.835,.862,T)*(1.-bare),thin=smoothstep(.66,.86,wear+F*.34)*(1.-bare);bare*=mix(1.,.55,blk);
// the lacquer: dark and deep where it is thick and sheltered, vermilion in the middle, chalky where sun and rain took the gloss
float deep=sat(.62*smoothstep(.62,.30,s1*.55+a*.45)+.40*head+.22*foot+.30*smoothstep(.60,.34,b)),sun=sat(.55*smoothstep(.46,.74,s1*.45+b*.55)+.35*up+.40*thin);
vec3 red=${REAL ? 'mix(vec3(.430,.072,.038),vec3(.250,.036,.022),deep*.75);red=mix(red,vec3(.440,.125,.076),sun*.70)' : 'mix(vec3(.580,.0450,.0112),vec3(.325,.0165,.0068),deep*.80);red=mix(red,vec3(.620,.083,.0210),sun*.72)'};red*=mix(.80,1.14,s2)*mix(1.,mix(.80,1.14,s3),fS);
float run=smoothstep(.56,.74,n3(L*vec3(21.,.30,21.)+33.))*smoothstep(.40,.62,a*.5+b*.5);red=mix(red,red*vec3(.52,.50,.60),run*.55);                       // dark runs of a hundred years of rain
float chalk=smoothstep(.56,.80,f3*.45+b*.35+s1*.28)*mix(.35,1.,thin);${REAL ? 'red=mix(red,vec3(.330,.175,.130),chalk*.50+.38*up*smoothstep(.3,.7,b)+.26*wthr*smoothstep(.45,.7,f3*.5+s1*.5));' : 'red=mix(red,vec3(.480,.085,.030),chalk*.34);'}
vec3 ink=mix(vec3(.0125,.0105,.0095),vec3(.040,.031,.024),s1*.45+s2*.35+tone*.2);ink=mix(ink,vec3(.105,.082,.060),chalk*.38+.30*smoothstep(.70,.80,f4)*b);vec3 pa=mix(red,ink,blk);
float fib=mix(s2,s3,.5*fS+.1);vec3 wo=c.rgb*mix(vec3(.72,.61,.50),vec3(1.10,.99,.86),a)*mix(.62,1.22,fib);wo=mix(wo,wo*vec3(1.45,.72,.48),(1.-blk)*.42*smoothstep(.97,.88,T));                // silver grey wood, a little red still sits in the grain next to the lacquer
alb=mix(pa,mix(vec3(.115,.040,.022),vec3(.030,.024,.020),blk),prim*.85);alb=mix(alb,wo,bare);
float clu=smoothstep(.44,.66,n3(L*vec3(3.4,1.7,3.4)+71.)*.7+s1*.3),speck=smoothstep(.60-.13*clu,.69-.13*clu,f4*.50+d*.30+mix(.5,fl,fS)*.20)*(1.-bare)*(.30+.70*clu);alb=mix(alb,mix(mix(vec3(.205,.105,.070),vec3(.300,.225,.170),f3),vec3(.125,.100,.078),blk),speck*mix(.70,.42,blk));                         // thousands of small knocks, in clusters
float gr=sat(post*(1.-smoothstep(.0,.55,y-.30))*.30*blk+foot*.34*smoothstep(.35,.7,b)+.42*smoothstep(.52,.80,d*.45+a*.55));alb*=mix(vec3(1.),vec3(.50,.43,.38),gr*.75);                      // dirt
${REAL ? REALP : ''}alb*=mix(vec3(1.),vec3(.10,.075,.06),sat(cr*.92+(1.-smoothstep(.0,.62,cav))*mix(.30,.9,bare)));
float wet=blk*post*(1.-smoothstep(.30,.46+.2*a,y));alb=mix(alb,mix(vec3(.030,.026,.018),vec3(.050,.060,.020),smoothstep(.40,.66,b*.6+d*.4)),wet*.5);
ro=mix(mix(.47,.60,s1*.6+tone*.4)+.20*chalk+.14*thin+.10*gr-.07*blk,.90,max(bare,prim*.7));ro=mix(ro,.95,cr);
ao=mix(.45,1.,cav)*(1.-.55*cr)*vC.a;if(vI.w>10.)ao*=mix(mix(.66,.95,blk),1.,smoothstep(.25,hi*.46,y))*mix(1.,.62,smoothstep(hi*.52,hi*.98,y)*(1.-smoothstep(hi*1.02,hi*1.1,y)));
${REAL ? 'ro=mix(ro,.97,.72);' : ''}// height in metres: hewn by hand, filled by the lacquer, cracked, and the skin ends in an edge of one millimetre
float H=(n3(L*vec3(17.,4.6,17.)+90.)-.5)*.0032+(s1-.5)*.0026+(s2-.5)*.0007+(1.-bare)*.0011+(1.-max(bare,prim))*.0004-cr*.0030+(s3-.5)*.00045*mix(.5,1.6,bare)*fS+(fl-.5)*.00022*fS;
vec3 t=vec3((m.xy*2.-1.)*mix(.34,1.35,bare),1.);
if(vC.g>.5){float r=length(vU-.5)*1.5;float ring=sin(r*260.+n2(vU*14.)*5.);alb=mix(mix(alb,wo*(.75+.18*ring),.55*(1.-blk)),alb,blk*.7);t=vec3(0.,0.,1.);H=0.;}
N=tnorm(G,vP,q,t);N=bump(N,vP,H);${NEAR_}`})
}
async function footMat(ctx,shroud=null) {   // like rockMat of road.js but the numbers come from vertex colours, so one mesh holds many stones
  const m = await rockMat(ctx, {vert:'vI=vec4(vC.r+aI.x*.37,vC.g,vC.b,0.);', color:true, shroud, warm:true, wvert:SOFT, vdecl:SOFTV}); return m
}
// ---- for skyroad.js. geometries: pillar (4.6 m, stands on y = 0, red), pillarFoot (black, 1 m), beam (6.4 m along x around 0), beamBig (curved, black top, 8.7 m), tie (6.6 m), post, wedge; stone: foot. materials {paint: aI = seed, age 0..1; stone: aI = seed, moss, tone}
export async function beamParts(ctx) {
  const G = f => { const w = new Wood; f(w); return w.mesh() }, r = .27
  return {geometries:{
    pillar:G(w => w.turn(0, 4.6, f => r*mix(1.05, .88, f), () => [0,0], 40, 22, {seed:3, capTop:1})), pillarFoot:G(w => w.turn(0, 1, f => r*1.13-(f > .985 ? .012 : 0), () => [0,0], 40, 10, {black:1, seed:17, bump:.006, capTop:1})),
    beam:G(w => w.beam(-3.2, 3.2, () => [0,0], () => [.27,.30], 30, {seed:5.7, q:3, slant:.05, round:.018})), tie:G(w => w.beam(-3.3, 3.3, () => [0,0], () => [.23,.135], 30, {seed:2.2, q:3})),
    beamBig:G(w => { const uw = 4.35, cu = x => .5*Math.abs(x/uw)**2.6; w.beam(-uw+.1, uw-.1, x => [cu(x)*.9, 0], () => [.35,.40], 40, {seed:6.1, q:3, slant:.12, round:.02}); w.beam(-uw, uw, x => [.255+cu(x), 0], () => [.17,.56], 40, {seed:9.4, q:3, slant:.10, black:1, round:.03}); w.beam(-uw-.02, uw+.02, x => [.365+cu(x)*1.04, 0], () => [.085,.74], 40, {seed:12.4, q:3, slant:.05, black:1, round:.022}) }),
    post:G(w => w.beam(-.25, .25, () => [0,0], () => [.34,.15], 4, {seed:4.4, q:3, upright:1, round:.01})), wedge:G(w => w.beam(-.11, .11, () => [0,0], () => [.07,.11], 2, {seed:1, q:2, round:.008})), foot:hewn(81, [.72,.74,.72], .034, {bev:.022, amp:.011, chip:.14})},
    materials:{paint:await paintMat(ctx), stone:await rockMat(ctx)}}
}
export async function build(ctx) {
  const FOG = [23, 34, 1], FAR = REAL ? [1e5, 2e5] : [58, 80], group = new T.Group, va = {soft:1, vert:'vC.a=1.-(1.-vC.a)*aI.z;'}, P = await paintMat(ctx, va), F = await footMat(ctx), P2 = await paintMat(ctx, {...va, shroud:FOG}), F2 = await footMat(ctx, FOG), P3 = await paintMat(ctx, {...va, shroud:FAR}), F3 = await footMat(ctx, FAR), sets = [], M = new T.Matrix4, q = new T.Quaternion, e = new T.Euler, R = rng(31), G = [...K.GATES, ...MORE]
  G.forEach((g,i) => { const o = K.at(g.s), l = K.at(g.s, -g.hw), r = K.at(g.s, g.hw); g.i = i; g.m = new T.Matrix4().compose(new T.Vector3(o.x, Math.max(l.y, r.y)-.01, o.z), q.setFromEuler(e.set((R()-.5)*.010, -o.h+(R()-.5)*.018+(i%2)*Math.PI, (R()-.5)*.010, 'YXZ')), new T.Vector3(1, 1+(R()-.5)*.012, 1)); g.seed = R(); g.dens = Math.max(...G.map(h => h === g ? 0 : 1-sm(1.3, 5, Math.abs(h.s-g.s)))); g.age = (g.s < 20 ? .30+.42*R() : 0) || (g.roof ? .72+.28*R() : .35+.55*R()) })
  for (const [roof,row] of [[0,0],[0,1],[1,0],[1,1]]) for (const hi of [1, 0]) {   // row 1 = the second row on the slope: it comes out of the mist when he is over the edge, so that the first picture stays open
    const L = G.filter(g => g.roof === roof && (roof ? (g.hw > 3.2 ? 0 : 1) : g.s > 30 ? 1 : 0) === row); if (!L.length) continue; const d = gate(roof, L[0], hi)
    for (const k of ['wood', 'stone']) { const I = new T.InstancedMesh(d[k], k === 'wood' ? (roof ? P3 : row ? P2 : P) : roof ? F3 : row ? F2 : F, L.length), a = new T.InstancedBufferAttribute(new Float32Array(L.length*4), 4); d[k].setAttribute('aI', a); I.frustumCulled = false; I.name = `gates ${roof} ${k} ${hi ? 'near' : 'far'}${row ? ' 2' : ''}`; I.userData.casc = 7; group.add(I); sets.push({I, a, L, hi}) }
  }
  const side = await roadside(ctx, {shroud:FOG}); group.add(side.group); let was = null
  const see = s => { side.see(s); const c = s-4, key = G.map(g => g.s < c-3 || g.s > c+190 ? 0 : g.s < c+20 ? 2 : 1).join(''); if (key === was) return; was = key
    for (const {I,a,L,hi} of sets) { let n = 0; for (const g of L) if (key[g.i] === (hi ? '2' : '1')) { I.setMatrixAt(n, g.m); a.setXYZW(n, g.seed, g.age, g.dens, g.roof ? 0 : 10+g.hgt); n++ } I.count = n; I.visible = n > 0; I.instanceMatrix.needsUpdate = true; a.needsUpdate = true } }
  see(K.S0)
  // the second row stands in the mist until he is over the edge, then it comes out gate by gate
  return {group, update(t,dt,r) { see(r.s); const k = K.sm(18, 32, r.s); for (const m of [P2, F2, ...side.row]) REAL ? m.uniforms.uShr.value.set(1e5, 2e5) : m.uniforms.uShr.value.set(mix(15, 46, k), mix(24, 66, k)) }}   // look b: every gate stands there from the first picture on, nothing fades in
}
