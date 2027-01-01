// PLANTS: moss, grass, ferns, bushes, ivy, roots and mountain pines. Shapes come from plantgen.js. Where they stand: the finished rock and road are looked at once from above and from the side
// (a depth picture made on the graphics card), so everything grows on the real stones, whatever they look like. Three levels of detail, chosen by distance to the camera.
import * as T from 'three'
import * as K from './track.js'
import {mat,fmat,hook,U,V3,val} from './core.js'
import {landAt,noise} from './land.js'
import * as GEN from './plantgen.js'
import {block,rockMat} from './road.js'
import {REAL} from './look.js'
const {rng} = GEN, {sm,mix,clamp} = K
const uDir = val(new T.Vector3(0, 0, -1))      // which way the bike goes
// ---- how plants move: wind in slow waves, trembling tips, and the bike that pushes them aside and drags them along
const MOVE = `uniform vec3 uDir;
vec3 sway(vec3 w,vec3 o,float a,float rn){float g=n2(o.xz*.13-uWind.xy*uT*.55)*.75+n2(o.xz*.6-uWind.xy*uT*1.7)*.35-.35;float ph=rn*6.283+o.x*1.7+o.z*1.3;
 vec3 d=vec3(uWind.x,0.,uWind.y)*(.10+.55*max(g,0.))*uWind.z+vec3(sin(uT*3.1+ph),sin(uT*4.3+ph*2.)*.4,cos(uT*2.6+ph*1.3))*.035*(1.+1.5*max(g,0.));
 vec2 b=w.xz-uBike.xz,f=uDir.xz;float al=dot(b,f);vec2 la=b-f*al;float l=length(la),h=exp(-l*l*.17)*(al>0.?exp(-al*al*.9):exp(al*.20)*(1.-.45*sin(al*1.35)))*min(uBike.w*.050,1.4)*step(abs(w.y-uBike.y),3.);
 d.xz+=la/max(l,.15)*h*.50+f*h*.75;d+=vec3(sin(uT*41.+ph),0.,cos(uT*37.+ph*2.))*h*.16;d.y-=h*.30;
 float m=length(d);d*=1./(1.+m*.55);d.y-=m*m*.35;return d*a;}
`
const wv = `{vec3 o=(uMM*instanceMatrix[3]).xyz;float a=vC.a*length(instanceMatrix[1].xyz);vec3 d=sway(w,o,a,vC.g+vI.x);w+=d;wp+=d;}`
// two levels of detail melt into each other: the whole part of vI.x says how much of this copy is there (1..31 = coming, 33..63 = going)
const MELT = `void melt(float x){float c=floor(x);if(c>.5){float q=ign(gl_FragCoord.xy)*32.;if(c<32.?q>c:q<=c-32.)discard;}}
`
// ---- one material for everything green or woody. vI: x seed, y how dry 0..1, z tone (.5 = normal), w kind of colour (0 olive .. 1 deep green; for flowers the colour)
export const green = shroud => mat({name:'plant', shroud, side:T.DoubleSide, color:true, uni:{uDir}, decl:MELT, vdecl:MOVE, wvert:wv, frag:`
#ifndef DEPTH
melt(vI.x);
#endif
float f=vC.r,rn=vC.g,k=vC.b;vec3 V=normalize(uCam-vP),B=normalize(vN);
if(k>.9){N=G=dot(B,V)<-.2?-B:B;vec3 q=vO*vec3(38.,13.,38.)+fract(vI.x)*9.;float c=fb3(q),e=n3(vO*vec3(70.,26.,70.)+3.),cr=smoothstep(.36,.52,c);alb=mix(vec3(.030,.022,.017),mix(vec3(.13,.095,.07),vec3(.20,.175,.15),e),cr);float ms=smoothstep(.15,.75,B.y+(c-.5)*1.6)*.7;alb=mix(alb,vec3(.06,.075,.018),ms*vI.w);ro=.88;ao=.45+.55*cr;N=bump(N,vP,.006*c);}
else{if(dot(B,V)<0.)B=-B;float tone=.55+.9*vI.z;vec3 a,t;
if(k<.3){B=normalize(B+vec3(0.,.55,0.));float dr=k>.1?1.:sat(vI.y*1.5-.25+(rn-.5)*.9);dr=max(dr,smoothstep(.72,1.,f)*.75*step(.35,rn)*(.4+vI.y));
 vec3 fr=mix(vec3(.022,.034,.007),mix(vec3(.066,.082,.021),vec3(.042,.070,.021),vI.w),sqrt(f)),dy=mix(vec3(.070,.050,.028),mix(vec3(.170,.148,.088),vec3(.125,.100,.058),rn),f);
 a=mix(fr,dy,dr);t=mix(mix(vec3(.026,.036,.009),vec3(.020,.034,.009),vI.w),vec3(.062,.052,.026),dr)*(.25+.75*f);ro=mix(.42,.62,dr);ao=mix(.30,1.,smoothstep(0.,.55,f));}
else if(k<.5){B=normalize(B+vec3(0.,.25,0.));float y=smoothstep(.72,1.,rn)*vI.y;
 a=mix(vec3(.035,.048,.013),vec3(.025,.047,.018),vI.w)*(.6+.9*rn);a=mix(a,vec3(.052,.064,.021),smoothstep(.45,1.,f)*(1.-vI.w*.6)*.8);a=mix(a,vec3(.12,.045,.02),y*.5);
 t=mix(vec3(.022,.032,.008),vec3(.016,.027,.008),vI.w)*(.35+.65*f);t=mix(t,vec3(.14,.045,.015),y*.5);ro=.56+.2*rn;ao=mix(.40,1.,smoothstep(.1,.7,f));}
else if(k<.7){B=normalize(B+vec3(0.,.35,0.));float old=step(.93,rn)*(1.-f);a=mix(vec3(.020,.032,.012),mix(vec3(.050,.066,.020),vec3(.028,.052,.022),vI.w),f*f)*(.75+.5*rn);a=mix(a,vec3(.15,.08,.03),old);t=mix(vec3(.024,.032,.008),vec3(.014,.027,.008),vI.w)*f*f;ro=.72;ao=mix(.38,1.,smoothstep(.12,.75,f));}
else{vec3 c=vI.w<.33?vec3(.80,.76,.74):vI.w<.66?vec3(.88,.50,.57):vec3(.42,.26,.66);a=c*(.8+.2*f);t=c*.4;ro=.5;}
${REAL ? `{float p0=n2(vP.xz*.55+3.)*.6+n2(vP.xz*2.1+9.)*.4,rb=fract(rn*7.31+vI.x*3.7),rc=fract(rn*17.7+vI.x*5.1);      // look b: straw, dead brown and dark blades stand between green ones of different age, the root is dark
if(k<.3){float st_=smoothstep(.30,.62,rb*.55+p0*.60+vI.y*.35-.12);vec3 dry=mix(vec3(.105,.078,.046),mix(vec3(.330,.265,.150),vec3(.245,.205,.130),rc),smoothstep(.0,.75,f));dry=mix(dry,vec3(.120,.078,.045),step(.80,rc));a=mix(mix(a*vec3(.98,.90,1.15),vec3(dot(a,vec3(.33))),.18)*mix(.62,1.25,rc),dry,st_);t=mix(t*.42,dry*vec3(.34,.30,.20)*f,st_);a*=mix(.34,1.,smoothstep(.0,.50,f));ro=max(ro,.72);}
else if(k<.7){float br=step(.86,rb)*.9+.35*smoothstep(.55,.75,p0);a=mix(mix(a,vec3(dot(a,vec3(.33)))*vec3(1.02,1.05,.86),.30)*mix(.60,1.30,rc),mix(vec3(.150,.088,.040),vec3(.235,.165,.085),rc),br);t=mix(t*.45,vec3(.055,.030,.010),br);a*=mix(.45,1.,smoothstep(.0,.45,f));ro=max(ro,.66);}}` : ''}alb=a*tone;tr=t*tone;G=normalize(B);N=normalize(B+V*(k<.3?.35:.95)*sat(dot(-V,uSun)));}`})
export const mossM = shroud => mat({name:'moss', shroud, side:T.DoubleSide, color:true, decl:MELT, frag:`
#ifndef DEPTH
melt(vI.x);
#endif
float f=vC.r,rn=vC.g,tone=.62+.76*vI.z;vec3 B=normalize(vN);float tip=f,ed=1.;

#ifndef DEPTH
if(vC.b<.1&&rn>.3){vec3 q=normalize(vO+vec3(0.,.35,0.))*rn*40.+fract(vI.x)*17.,i=floor(q-.5);float d=9.;vec3 id=vec3(0.);for(int k=0;k<8;k++){vec3 c=i+vec3(k&1,(k>>1)&1,k>>2),r=h33(c),e=c+.5+(r-.5)*.8-q;float l=dot(e,e);if(l<d){d=l;id=r;}}
 float top=(.45+.55*id.x)*(1.-.45*vC.a*vC.a);tip=f/top;if(f>.01&&tip>1.-d*2.2)discard;rn=id.y;B=normalize(B+(id-.5)*.9*f);ed=1.-.5*d;}
#endif
if(rn<.3&&vC.b<.1){tip=.55+.3*n3(vP*9.);B=normalize(B+(h33(floor(vP*60.))-.5)*.5);}else tip=max(tip,sat(1.4-rn*3.)*.6*(1.-step(.1,vC.b)));
N=G=B;float c=smoothstep(.08,.95,tip),e=.7+.6*n3(vP*19.);
vec3 a=mix(vec3(.020,.026,.008),vec3(.068,.084,.019),c),y=mix(vec3(.034,.033,.012),vec3(.100,.098,.027),c),g=mix(vec3(.014,.024,.008),vec3(.046,.070,.018),c);
a=mix(a,y,sat(vI.y*1.3-.25+(rn-.5)*.5));a=mix(a,g,vI.w*.8);alb=a*tone*e*ed;tr=mix(vec3(.026,.034,.007),vec3(.036,.036,.010),vI.y)*tone*e*c*c;ro=.9;ao=mix(.42,1.,smoothstep(.0,.7,tip));${REAL ? `{float p0=n2(vP.xz*.9+3.)*.55+n2(vP.xz*3.7+9.)*.30+n3(vP*13.)*.15,dr_=smoothstep(.44,.62,p0+vI.y*.18-.05+(rn-.5)*.12);      // look b: dark olive cushions with dry brown places
vec3 wet_=mix(vec3(.016,.020,.008),mix(vec3(.050,.058,.027),vec3(.074,.076,.038),rn),c),dry_=mix(vec3(.040,.030,.018),mix(vec3(.138,.110,.070),vec3(.180,.152,.105),rn),c);alb=mix(wet_,dry_,dr_*.85)*tone*e*ed;tr=mix(wet_,dry_*.6,dr_)*.16*tone*c*c;ro=.97;}` : ''}`})
// ---- many copies of a few shapes with levels of detail. lv: [{g:[geometries], m, to:metres, casc}], add(...) then done()
let AWAY = false   // s 271 to 408: the stone tower at 40, -560 is away (rock.js), its plants too
class Field {
  constructor(name,lv,{cone=true,cap=[],ref=0,low=.7}={}) { this.low = low; this.name = name; this.lv = lv = lv.map(l => ({...l})); this.D = []; this.S = lv[0].g.length; this.group = new T.Group; this.cone = cone; this.cap = cap; this.ref = ref; this.max = lv[lv.length-1].to }
  add(m,k,a,b,c,d) { this.D.push([m, k%this.S, a, b, c, d]) }
  done() {   // sorted into cells of 14 m, so that far ones can be skipped quickly
    const key = m => { const e = m.elements; return Math.floor(e[12]/14)*4096+Math.floor(e[14]/14) }, D = this.D, n = D.length, ks = new Float64Array(n), M = new Float32Array(n*20), kind = new Uint8Array(n); for (let i = 0;i < n;i++) ks[i] = (key(D[i][0])+4e6)*1048576+i; ks.sort()
    for (let i = 0;i < n;i++) { const [m,k,a,b,c,d] = D[ks[i]%1048576]; M.set(m.elements, i*20); M[i*20+16] = a; M[i*20+17] = b; M[i*20+18] = c; M[i*20+19] = d; kind[i] = k } this.take(n, M, kind)
  }
  take(n,M,kind) {
    this.n = n; this.M = M; this.kind = kind; this.D = null; this.cells = []; let ck = null, c = null; const N = this.N = new Array(this.S).fill(0), far = this.far = new Float32Array(n).fill(1)
    for (let i = 0;i < n;i++) { const e = i*20, x = M[e+12], y = M[e+13], z = M[e+14], k = Math.floor(x/14)*4096+Math.floor(z/14); N[kind[i]]++; if (k !== ck) { ck = k; this.cells.push(c = {a:i, b:i, x0:1e9, y0:1e9, z0:1e9, x1:-1e9, y1:-1e9, z1:-1e9}) } c.b = i+1; if (x < c.x0) c.x0 = x; if (x > c.x1) c.x1 = x; if (y < c.y0) c.y0 = y; if (y > c.y1) c.y1 = y; if (z < c.z0) c.z0 = z; if (z > c.z1) c.z1 = z
      if (this.ref) far[i] = clamp(this.ref/Math.sqrt(Math.max(M[e]**2+M[e+1]**2+M[e+2]**2, M[e+4]**2+M[e+5]**2+M[e+6]**2, M[e+8]**2+M[e+9]**2+M[e+10]**2)), this.low, 2.6) }
    for (const [j,l] of this.lv.entries()) l.o = l.g.map((g,k) => {
      const cap = Math.max(1, Math.min(N[k], this.cap[j] || 1e9)), q = g.clone(), I = new T.InstancedBufferAttribute(new Float32Array(cap*4), 4); I.setUsage(T.DynamicDrawUsage); q.setAttribute('aI', I)
      const o = new T.InstancedMesh(q, l.m, cap); o.instanceMatrix.setUsage(T.DynamicDrawUsage); o.count = 0; o.frustumCulled = false; o.userData.casc = l.casc ?? 7; if (!l.casc && l.casc !== undefined) o.userData.noShadow = true; o.name = `${this.name}${j}${k}`; this.group.add(o); return o
    })
  }
  put(l,i,code,fade,cnt) {
    const M = this.M, j = i*20, k = this.kind[i], o = this.lv[l].o[k], c = cnt[l][k]; if (c >= o.instanceMatrix.count) return; cnt[l][k]++
    const E = o.instanceMatrix.array, e = c*16; for (let q = 0;q < 16;q++) E[e+q] = M[j+q]; if (fade < 1) for (let q = 0;q < 12;q++) E[e+q] *= fade
    const A = o.geometry.attributes.aI.array, b = c*4; A[b] = clamp(M[j+16], .002, .998)+code; A[b+1] = M[j+17]; A[b+2] = M[j+18]; A[b+3] = M[j+19]
  }
  fill(p,f) {
    const M = this.M, L = this.lv, S = this.S, cnt = L.map(() => new Array(S).fill(0)), mx = this.max
    for (const q of this.cells) { if (AWAY && q.x1 > 24 && q.x0 < 56 && q.z1 > -578 && q.z0 < -542) continue; const ax = Math.max(q.x0-p.x, 0, p.x-q.x1), ay = Math.max(q.y0-p.y, 0, p.y-q.y1), az = Math.max(q.z0-p.z, 0, p.z-q.z1); if (ax*ax+ay*ay+az*az > mx*mx) continue
    for (let i = q.a;i < q.b;i++) {
      const j = i*20, x = M[j+12]-p.x, y = M[j+13]-p.y, z = M[j+14]-p.z, d2 = x*x+y*y+z*z; if (d2 > mx*mx) continue
      const d0 = Math.sqrt(d2), d = d0*this.far[i], a = (x*f.x+y*f.y+z*f.z)*this.far[i]; if (d > mx) continue; if (d > 5 && a < (this.cone || d0 > 45 ? .42*d : -.3*d)) continue
      const h = M[j+16], fade = clamp((mx*(1-.45*h)-d)/(mx*.12), 0, 1); if (fade <= 0) continue
      const dl = d0*Math.min(this.far[i], 1.25), kf = .88+.24*h; let l = 0; while (l < L.length-1 && dl > L[l].to*kf) l++
      let code = 0; if (l < L.length-1) { const e = L[l].to*kf, b = Math.min(Math.max(.10*e, 1.2), .3*e), t = (dl-e+b)/b; if (t > .02) { code = 1+Math.min(30, t*31|0); this.put(l+1, i, code, fade, cnt) } }
      this.put(l, i, code && code+32, fade, cnt)
    } }
    L.forEach((l,q) => l.o.forEach((o,k) => { const c = cnt[q][k]; o.count = c; o.visible = c > 0; const a = o.geometry.attributes.aI; o.instanceMatrix.clearUpdateRanges(); a.clearUpdateRanges(); if (c) { o.instanceMatrix.addUpdateRange(0, c*16); a.addUpdateRange(0, c*4) } o.instanceMatrix.needsUpdate = a.needsUpdate = true }))
    this.cnt = cnt
  }
}
// ---- looks at the finished stones. top(...) = from above, face(...) = from the side; answers with a picture of distances
class Probe {
  constructor(ctx) { this.P = ctx.P; this.src = ['rock','road','temple'].map(n => ctx.get(n)?.group || null); this.any = this.src.slice(0, 2).some(Boolean); this.rt = {} ; this.m = fmat(`uniform highp sampler2D tA,tB,tC;void main(){float a=texelFetch(tA,ivec2(gl_FragCoord.xy),0).r,b=texelFetch(tB,ivec2(gl_FragCoord.xy),0).r,c=texelFetch(tC,ivec2(gl_FragCoord.xy),0).r;o0=vec4(a>=1.?-1.:a,b>=1.?-1.:b,c>=1.?-1.:c,1.);}`, {tA:val(null), tB:val(null), tC:val(null)}) }
  size(w,h) { const k = w+'x'+h; return this.rt[k] ||= (() => { const mk = () => { const t = new T.WebGLRenderTarget(w, h, {type:T.UnsignedByteType, format:T.RedFormat, minFilter:T.NearestFilter, magFilter:T.NearestFilter}); t.depthTexture = new T.DepthTexture(w, h, T.UnsignedIntType); return t }; return [mk(), mk(), mk(), new T.WebGLRenderTarget(w, h, {type:T.FloatType, depthBuffer:false, minFilter:T.NearestFilter, magFilter:T.NearestFilter})] })() }
  look(eye,dir,up,hw,hh,depth,w,h,tem=false,only=null) {
    const r = this.P.r, c = new T.OrthographicCamera(-hw, hw, hh, -hh, 0, depth); c.position.copy(eye); c.up.copy(up); c.lookAt(eye.clone().add(dir)); c.updateMatrixWorld(); c.updateProjectionMatrix(); const vp = new T.Matrix4().multiplyMatrices(c.projectionMatrix, c.matrixWorldInverse), [a,b,t,f] = this.size(w, h)
    ;(only ? [only, null, null] : this.src).forEach((g,i) => {
      r.setRenderTarget(i === 2 ? t : i ? b : a); r.setClearColor(0, 0); r.clear(); if (!g || i === 2 && !tem) return; const vis = g.visible; g.visible = true; g.updateMatrixWorld(true); const L = [], X = []
      g.traverse(o => { if (!o.isMesh) return; const d = o.material.userData?.depth; if (d) { L.push([o, o.material]); o.material = d; d.uniforms.uVPS.value.copy(vp); if (o.onBeforeRender !== hook) o.onBeforeRender = hook } else { X.push([o, o.layers.mask]); o.layers.mask = 0 } }); r.render(g, c); g.visible = vis; for (const [o,m] of L) o.material = m; for (const [o,m] of X) o.layers.mask = m
    })
    this.P.pass(this.m, f, {tA:a.depthTexture, tB:b.depthTexture, tC:t.depthTexture}); const D = new Float32Array(w*h*4); r.readRenderTargetPixels(f, 0, 0, w, h, D); r.setRenderTarget(null)
    return new View(D, vp, c, depth, w, h, hw, hh)
  }
  free() { for (const k in this.rt) for (const t of this.rt[k]) { t.depthTexture?.dispose(); t.dispose() } this.m.dispose() }
}
class View {
  constructor(D,vp,c,depth,w,h,hw,hh) { Object.assign(this, {D, vp, w, h, depth, hw, hh}); this.o = c.position.clone(); const e = c.matrixWorld.elements; this.R = V3(e[0], e[1], e[2]); this.Up = V3(e[4], e[5], e[6]); this.F = V3(-e[8], -e[9], -e[10]); this.px = 2*hw/w; this.py = 2*hh/h }
  pix(x,y,z) { const a = x-this.o.x, b = y-this.o.y, c = z-this.o.z, R = this.R, W = this.Up; return [Math.floor((a*R.x+b*R.y+c*R.z)/this.px+this.w/2), Math.floor((a*W.x+b*W.y+c*W.z)/this.py+this.h/2)] }
  d(i,j) { if (i < 0 || j < 0 || i >= this.w || j >= this.h) return -1; const k = (j*this.w+i)*4, a = this.D[k], b = this.D[k+1]; return a < 0 ? b : b < 0 ? a : Math.min(a, b) }
  temple(i,j,m) { for (const [x,y] of [[0,0],[-m,0],[m,0],[0,-m],[0,m]]) { const a = clamp(i+x, 0, this.w-1), b = clamp(j+y, 0, this.h-1), t = this.D[(b*this.w+a)*4+2]; if (t >= 0 && t < this.d(i, j)+.02) return true } return false }
  isRoad(i,j) { const k = (j*this.w+i)*4, a = this.D[k], b = this.D[k+1]; return b >= 0 && (a < 0 || b <= a) }
  at(i,j) { const d = this.d(i, j); if (d < 0) return null; const x = (i+.5-this.w/2)*this.px, y = (j+.5-this.h/2)*this.py; return V3().copy(this.o).addScaledVector(this.R, x).addScaledVector(this.Up, y).addScaledVector(this.F, d*this.depth) }
  nor(i,j,k=2) { const a = this.d(i-k, j), b = this.d(i+k, j), c = this.d(i, j-k), e = this.d(i, j+k); if (a < 0 || b < 0 || c < 0 || e < 0) return null; const x = (b-a)*this.depth/(2*k*this.px), y = (e-c)*this.depth/(2*k*this.py); return V3().copy(this.F).negate().addScaledVector(this.R, x).addScaledVector(this.Up, y).normalize() }
}
const M = new T.Matrix4, q0 = new T.Quaternion, q1 = new T.Quaternion, Y = V3(0, 1, 0), Z = V3(0, 0, 1)
// place: point p, upright direction n, turn a around it, size s (or [x,y,z])
export const place = (p,n,a,s) => { q0.setFromUnitVectors(Y, n); q1.setFromAxisAngle(Y, a); const S = Array.isArray(s) ? V3(...s) : V3(s, s, s); return M.clone().compose(p, q0.multiply(q1), S) }
// on a wall: +z looks out of it, y stays up; tilt turns it in the plane of the wall
export const wallAt = (p,n,s,tilt=0,yaw=0) => { const h = V3(n.x, n.y*.35, n.z).normalize(); const x = V3().crossVectors(Y, h).normalize(), y = V3().crossVectors(h, x), m = new T.Matrix4().makeBasis(x, y, h); q0.setFromRotationMatrix(m); q1.setFromAxisAngle(Z, tilt); q0.multiply(q1); q1.setFromAxisAngle(Y, yaw); const S = Array.isArray(s) ? V3(...s) : V3(s, s, s); return M.clone().compose(p, q0.multiply(q1), S) }
// ---- everything that clings to walls: looks at the rock from the side and finds ledges, upper edges and cracks. size = how big the plants are, st = metres between two tries
const VIEWS = PL => {
  const L = [], c = K.at(263), mid = V3(c.x, c.y, c.z)
  for (const [az,w] of [[186,13],[186+90,24],[186-90,24],[6,13]]) { const a = az*Math.PI/180, d = V3(-Math.sin(a), 0, Math.cos(a)); L.push({n:'pillar', p:mid.clone().addScaledVector(d, -45).add(V3(0, -27, 0)), d, w, h:32, depth:46, st:.42, size:1}) }
  for (let s = 72;s < 184;s += 28) { const o = K.at(s+14), f = V3(Math.sin(o.h), 0, -Math.cos(o.h)), r = V3(Math.cos(o.h), 0, Math.sin(o.h)); for (const e of [-1,1]) L.push({n:'ridge', p:V3(o.x, o.y-22, o.z).addScaledVector(r, e*40), d:r.clone().multiplyScalar(-e), w:15, h:28, depth:40, st:.5, size:1}) }
  for (let s = 188;s < 540;s += 32) { const o = K.at(s+16), r = V3(Math.cos(o.h), 0, Math.sin(o.h)); L.push({n:'cliff', min:s < 284 ? 0 : s < 330 ? 24 : 8, p:V3(o.x, -14, o.z).addScaledVector(r, s < 284 ? 30 : 0), d:r, w:18, h:62, depth:130, st:1.05, size:2.4}) }
  for (const [,x,z,y,k] of PL || []) {   // from where he comes, from the place where he is nearest, and from above
    if (!k) continue; let b = 1e9, bs = 0; for (let s = 0;s < K.LEN-40;s += 10) { const o = K.at(s), d = Math.hypot(o.x-x, o.z-z); if (d < b) { b = d; bs = s } }
    for (const s of [Math.max(0, bs-60)]) { const o = K.at(s), d = V3(x-o.x, 0, z-o.z).normalize(); L.push({n:'far', c:[x, y, z, k], p:V3(x, y-14, z).addScaledVector(d, -40), d, w:18*k, h:19, depth:60, st:2, size:1.9}) }
    L.push({n:'far', c:[x, y, z, k], top:V3(x, y, z), p:V3(x, y+30, z), d:V3(0, -1, 0), w:18*k, h:18*k, depth:60, st:2, size:1.9})
  }
  return L
}
// free room for rider and camera: a ball of radius r around c must stay outside the tube over the road and along the flights
const free = (c,r,s0,range=30) => { const q = K.locate(c.x, c.y, c.z, s0, range), w = K.at(q.s).w; return Math.abs(q.t) > w+1.1+r || q.u > 5.5+r || q.u < -1.2-r }
const gone = (s,t) => t < -3.2 && Math.abs(s-88) < 4      // the old spur of a tree at s 88: nothing grows there
const spaced = (L,p,d) => { for (const q of L) if (q.distanceToSquared(p) < d*d) return false; L.push(p.clone()); return true }
// the crown of the great cliff, seen from above: old pines with flat clouds of needles along every upper edge, in groups, bushes between them
const FA = K.FALLS?.at, fallD = p => FA ? Math.hypot(p.x-FA[0], p.z-FA[1]) : 99      // distance to the middle of the waterfall: nothing may hang across the water
function crown(pr,F,R,PIN) {
  for (let s = 174;s < 552;s += 24) {
    const o = K.at(s+12), r = V3(Math.cos(o.h), 0, Math.sin(o.h)), fw = V3(Math.sin(o.h), 0, -Math.cos(o.h)), top = 150, dep = 230, v = pr.look(V3(o.x, top, o.z).addScaledVector(r, 78), V3(0, -1, 0), fw, 62, 12, dep, 248, 48, true)
    for (let j = 0;j < v.h;j += 3) for (let i = 0;i < v.w;i += 3) {
      const ii = i+(R()*3|0), jj = j+(R()*3|0), p = v.at(ii, jj); if (!p || p.y < -12 || v.isRoad(ii, jj) || v.temple(ii, jj, 5) || (p.x-o.x)*r.x+(p.z-o.z)*r.z < (s < 280 ? 30 : s < 330 ? 24 : 12)) continue; const n = v.nor(ii, jj, 1); if (!n || n.y < .4) continue
      let de = 99; for (const k of [1.5,3,4.5,6,8,10,13,16]) { const [a,b] = v.pix(p.x-r.x*k, 0, p.z-r.z*k), d = v.d(a, b); if (p.y-(d < 0 ? -99 : top-d*dep) > 6+k*.6) { de = k; break } } if (de > 16) continue
      const c = noise(p.x*.055+5, p.z*.055), e = 1-de/22; if (R() < (.06+.34*sm(.40, .70, c))*e) { const sc = 3.2+3.4*R()+3*sm(.4, .8, c)*R(); if (fallD(p) > 6.5+sc*.45 && !(FA && p.y < 19 && p.z < FA[1]-19 && fallD(p) < 45) && spaced(PIN, p, sc*.62)) { F.pineC.add(place(p.addScaledVector(Y, -.1), Y.clone().addScaledVector(r, de < 5 ? -.10-.25*R() : 0).normalize(), R()*6.3, sc), 3+(R()*2|0), R(), 0, .25+.45*R(), .35+.6*R()); continue } }
      if (R() < .10*e && fallD(p) > 8) F.shrubC.add(wallAt(p, r.clone().negate(), .9+1.2*R(), (R()-.5)*.5, (R()-.5)*1.2), R()*4|0, R(), .15*R(), .2+.5*R(), .3+.6*R())
    }
  }
}
function walls(ctx,pr,F,R) {
  const PIN = [], SHR = [], CH = []; if (ctx.get('rock')) crown(pr, F, R, PIN)
  for (const W of VIEWS(ctx.get('rock')?.PL)) {
    const far = W.n === 'far', res = far ? .16 : W.n === 'cliff' ? .14 : .08, w = Math.round(2*W.w/res), h = Math.round(2*W.h/res), v = pr.look(W.p, W.d, W.top ? V3(0, 0, -1) : V3(0, 1, 0), W.w, W.h, W.depth, w, h, W.n === 'cliff'), g = Math.max(1, Math.round(W.st/res)), z = W.size, e = Math.round(.5*z/res), big = W.n !== 'pillar' && W.n !== 'ridge', suf = far ? 'P' : big ? 'C' : ''
    for (let y0 = 0;y0 < h;y0 += g) for (let x0 = 0;x0 < w;x0 += g) {
      const i = Math.floor(x0+R()*g), j = Math.floor(y0+R()*g), p = v.at(i, j); if (!p || p.y < K.CLOUD_Y-2 || W.min && v.d(i, j)*W.depth < W.min || v.isRoad(i, j) || W.n === 'cliff' && v.temple(i, j, 12)) continue
      if (W.c && (p.y > W.c[1]+7*W.c[3] || Math.hypot(p.x-W.c[0], p.z-W.c[2]) > 17*W.c[3])) continue   // that is the great cliff, not this pillar
      if (W.top) { const n = v.nor(i, j, 3), r = R(), c = noise(p.x*.13, p.z*.13); if (!n || n.y < .5 || p.y < W.top.y-9) continue
        if (r < .04+.14*c) F.pineP.add(place(p, Y, R()*6.3, 2.6+3.2*R()), 3+(R()*2|0), R(), 0, .3+.5*R(), R()); else if (r < .10+.22*c) F.wallP.add(place(p, Y, R()*6.3, 1.0+1.5*R()), R()*3|0, R(), R()*.7, .3+.5*R(), R()); continue }
      const near = far ? null : K.locate(p.x, p.y, p.z, big ? undefined : W.n === 'pillar' ? 263 : 128, big ? 0 : 62); if (!big && !far && W.n === 'ridge' && gone(near.s, near.t)) continue; if (!big && Math.abs(near.t) < near_w(near.s)+.5 && near.u > -.6 || W.n === 'ridge' && Math.abs(near.t) > 24) continue
      const n = v.nor(i, j, 2); if (!n) continue; const n2 = v.nor(i, j, Math.round(.45/res)) || n, up = n2.y*.5+n.y*.5, d = v.d(i, j), da = v.d(i, j+e), rim = da < 0 || (da-d)*v.depth > 1.1*z, dbl = v.d(i, j-e), over = dbl > 0 && (dbl-d)*v.depth > .8*z
      const c1 = noise(p.x*.11/z*1.6+3, p.y*.13/z*1.6+p.z*.09), c2 = noise(p.x*.5+p.z*.43, p.y*.6), r = R(), band = big ? (far ? .45*clamp(1-(W.p.y+14-p.y)/16, 0, 1) : 1)*sm(.53, .74, noise((p.x*.6+p.z*.8)*.085+7, p.y*.028)*.65+noise((p.x*.6+p.z*.8)*.31, p.y*.10+3)*.35) : 0, out = V3(n2.x, 0, n2.z).normalize(), nf = big ? 1-sm(25, 50, fallD(p)) : 0, S = z*(.65+.7*R())*(big ? .62+.40*nf : .8)
      const tn = noise(p.x*.17+p.z*.13+50, p.y*.12), hu = noise(p.x*.09+p.z*.11+20, p.y*.07+9), put0 = (f,k,m,dry,hue) => F[suf === 'C' && f === 'wall' ? 'shrubC' : f+suf]?.add(m, suf === 'C' && f === 'wall' ? R()*4|0 : k, R(), big ? dry*.22 : dry, clamp((far ? 0 : suf === 'C' ? -.02 : .10)+.62*tn+.30*R(), 0, 1), f === 'wall' ? clamp((hu*1.5-.35+.3*(hue-.5))*(big ? .4 : 1)+(far ? .25 : 0), 0, 1) : hue)
      const put = (f,k,m,dry,hue) => { if (big && fallD(p) < 6.5+m.getMaxScaleOnAxis()*(f === 'pine' ? .7 : .45)) return; if (big && (f === 'pine' || f === 'wall') && p.y < 19 && p.z < FA[1]-19 && p.z > FA[1]-42 && p.x < 107 && m.getMaxScaleOnAxis() > 1.3) return;
        if (big && !far && f === 'wall' && FA && CH.length < 0 && p.z > FA[1]+5 && fallD(p) > 11 && fallD(p) < 25 && p.y > 0 && p.y < 21 && n.y > .1 && spaced(CH, p, 6.5)) { F.cherryC.add(wallAt(p, out, 3.0+1.5*R(), (R()-.5)*.5, (R()-.5)*.6), R()*2|0, R(), 0, .5+.4*R(), .5); return }   // the left edge of the waterfall stays clean against the sky
        if (f === 'pine' || f === 'wall') { const sc = m.getMaxScaleOnAxis(), pine = f === 'pine', c = p.clone().addScaledVector(out, sc*(pine ? .25 : .2)); c.y += sc*(pine ? .5 : 0)
        if (!far && !big && !free(c, sc*(pine ? .55 : .5), W.n === 'pillar' ? 252 : 128, W.n === 'pillar' ? 40 : 62)) return; if (pine ? !spaced(PIN, p, sc*(far ? .55 : .95)) : !spaced(SHR, p, sc*(big ? .28 : .7))) return } put0(f, k, m, dry, hue) }
      if (big && !rim && R() < band*(up > .1 ? .34 : .07)) { put('wall', R()*3|0, wallAt(p, out, S*(.55+.9*c2+.7*band*R()), (R()-.5)*.6, (R()-.5)*.8), R()*.8, R()); if (R() < .30 && up > .05) put('pine', R()*3|0, wallAt(p, out, 2.0+3.0*R(), (R()-.5)*.5, (R()-.5)), 0, .2+.6*R()) }
      if (rim) {
        if (r < (W.n === 'ridge' ? (Math.abs(near.t) > 4.6 && near.u < 1.6 ? .04*c1 : 0) : big ? .05+.12*c1 : .03+.06*c1)) put('pine', R()*3|0, wallAt(p.clone().addScaledVector(out, -.05*z), out, (1.5+1.6*R())*(big ? 2.3 : 1), (R()-.5)*.5, (R()-.5)*1.1), 0, R())
        else if (r < (big ? .12+.20*c1+.10*nf : .05+.09*c1)) put('wall', R()*3|0, wallAt(p.clone().addScaledVector(out, -.05), out, S*(.9+.8*c2), (R()-.5)*.5, (R()-.5)*.8), R()*.7, R())
        else if (r < .20 && !big) put('ivy', R()*3|0, wallAt(p.clone().addScaledVector(out, -.02), out, .7+.7*R(), 0, (R()-.5)*.4), R()*.5, R())
        if (R() < .32) put('grass', 1+(R()*4|0), place(p, n.clone().lerp(Y, .5).add(out.multiplyScalar(.35)).normalize(), R()*6.3, S*(big ? 1.6 : 1.1)), .3+.6*R(), R()*.5)
      } else if (up > .42) {
if (c2 > .30 && !big) for (let m = 0;m < 3;m++) { const [ii,jj] = [i+Math.round((R()-.5)*.5/res), j+Math.round((R()-.5)*.3/res)], pp = v.at(ii, jj), nn = v.nor(ii, jj, 2); if (!pp || !nn || nn.y < .4) continue; const k = S*(.05+.09*R()*c2); put0('moss', R()*3|0, place(pp.addScaledVector(nn, -.01), nn, R()*6.3, [k*(.8+.4*R()), k*.7, k]), clamp(c1+.2*R()-.15, 0, 1), R()*.8) }
        if (R() < .14) put('grass', 1+(R()*4|0), place(p, n.clone().lerp(Y, .6).normalize(), R()*6.3, S*(big ? 1.5 : 1)), .25+.6*R(), R()*.5)
        if (r < .012+.03*c1) put('pine', R()*3|0, wallAt(p, out, (.9+1.3*R())*(big ? 2.2 : 1), (R()-.5)*.5, (R()-.5)), 0, R()); else if (r < .02+.08*c1*c1) put('wall', R()*3|0, wallAt(p, out, S*(.7+.7*c2), (R()-.5)*.5, (R()-.5)*.8), R()*.8, R())
      } else if (c1 > .55) { if (r < .004+.012*(c1-.5)) put('wall', R()*3|0, wallAt(p, out, S*.8, (R()-.5)*.6, (R()-.5)*.8), R()*.8, R()); else if (r < .035 && over) put('ivy', R()*3|0, wallAt(p, out, big ? 2.4*S/z : S, 0, 0), R()*.5, R()) }
    }
  }
}
// ---- old roofs: moss in the channels between the tiles, thicker towards the sides, here and there a small fern or a few blades
function roofs(ctx,pr,F,R) {
  const g = ctx.get('temple')?.group; if (!g) return
  for (const [a,b] of [[K.zone('roof1a').a+1, K.zone('roof1c').b-8], [K.zone('roof2a').a+6, K.zone('roof2b').b-1]]) for (let s0 = a;s0 < b;s0 += 8) {
    const c = K.at(s0+4), fw = V3(Math.sin(c.h), 0, -Math.cos(c.h)), v = pr.look(V3(c.x, c.y+8, c.z), V3(0, -1, 0), fw, 10, 5, 22, 1000, 500, false, g)
    for (let j = 6;j < v.h-6;j += 5) for (let i = 6;i < v.w-6;i += 5) {
      const ii = i+(R()*5|0), jj = j+(R()*5|0), d0 = v.d(ii, jj); if (d0 < 0) continue; const e = (v.d(ii-5, jj)+v.d(ii+5, jj))/2, jd = (d0-e)*v.depth; if (e < 0 || jd < .025 || jd > .3) continue
      const p = v.at(ii, jj), q = K.locate(p.x, p.y, p.z, s0+4, 7), at = Math.abs(q.t), W = K.at(q.s).w; if (at < 2.3 || at > W+.2 || q.s < s0 || q.s >= Math.min(b, s0+8) || Math.abs(q.u) > 2.5) continue
      const n1 = noise(p.x*.42+3, p.z*.42+60), n2 = noise(p.x*2.3+8, p.z*2.3), f = n1*.68+n2*.32+.10*sm(2.5, W, at); if (f < .665 || R() > .10+(f-.665)*1.8) continue
      const n = v.nor(ii, jj, 5) || Y, k = (.013+.017*R())*(.6+clamp((f-.625)/.12, 0, 1)*.7); F.moss.add(place(p.addScaledVector(Y, -.004), n.clone().lerp(Y, .6).normalize(), R()*6.3, [k, k*(.5+.3*R()), k*(1+R())]), R()*3|0, R(), .12*R(), .02+.18*R(), .3+.5*n2)
      if (f > .74 && R() < .01) (R() < .4 ? F.fern : F.grass).add(place(p, n.clone().lerp(Y, .8).normalize(), R()*6.3, .28+.25*R()), 0, R(), .3+.5*R(), .3+.4*R(), .5*R())
    }
  }
}
// ---- the limb of the giant tree: moss cushions on the upper sides of its bark ridges and small ferns that sit on it. The middle stays free for the wheels
function branch(ctx,pr,F,R) {
  const g = ctx.get('bigtree')?.group; if (!g) return; const a = K.zone('branchA').a+2, b = K.zone('lip').b-.5
  for (let s0 = a;s0 < b;s0 += 7) {
    const len = Math.min(7, b-s0), c = K.at(s0+3.5), fw = V3(Math.sin(c.h), 0, -Math.cos(c.h)), v = pr.look(V3(c.x, c.y+4.2, c.z), V3(0, -1, 0), fw, 8, 6, 16, 640, 480, false, g)
    for (let j = 4;j < v.h-4;j += 4) for (let i = 4;i < v.w-4;i += 4) {
      const ii = i+(R()*4|0), jj = j+(R()*4|0), p = v.at(ii, jj); if (!p) continue; const n = v.nor(ii, jj, 3); if (!n || n.y < .35) continue; const q = K.locate(p.x, p.y, p.z, s0+3.5, 8), at = Math.abs(q.t); if (q.s < s0 || q.s >= s0+len || q.u > 1.2 || at < 3.5) continue
      const lt = noise(q.t*2.9+7+noise(q.s*.3, 4)*1.5, q.s*.20), n1 = noise(q.t*.8, q.s*.22+30), n3 = noise(p.x*5, p.z*5), f = lt*.54+n1*.26+n3*.20+.13*sm(1.2, 3.0, at)-.25*sm(1.7, .9, at)-Math.max(0, .7-n.y)*.4; if (f < .64 || R() > .25) continue
      const k = clamp((f-.64)/.10, 0, 1), r = (.034+.050*R())*(.5+.8*k); F.moss.add(place(p.addScaledVector(n, -.008), n, R()*6.3, [r*(.85+.3*R()), r*(.28+.22*R()), r]), R()*3|0, R(), clamp(.50+.7*n1+.3*(R()-.5), 0, 1), .16+.42*R(), n3*.22)
    }
  }
}
// ---- moss on the granite feet of the gates: points on their real surface
function feet(ctx,F,R) {
  const G = ctx.get('gates')?.group; if (!G) return; const a = V3(), b = V3(), c = V3(), n = V3(), P = {}
  G.traverse(o => { const m = /^gates (\d) stone near/.exec(o.name || ''); if (!m) return; const q = o.geometry, p = q.attributes.position, I = q.index, L = P[m[1]] = [], T3 = []; let A = 0
    for (let i = 0;i < I.count;i += 3) { a.fromBufferAttribute(p, I.getX(i)); b.fromBufferAttribute(p, I.getX(i+1)); c.fromBufferAttribute(p, I.getX(i+2)); n.crossVectors(b.clone().sub(a), c.clone().sub(a)); const l = n.length()/2; n.normalize(); const w = l*(n.y > .5 ? 1 : a.y < .10 ? .9 : n.y > .12 ? .8 : .42); A += w; T3.push([A, a.clone(), b.clone(), c.clone(), n.clone()]) }
    for (let k = 0;k < 2300;k++) { const x = R()*A; let lo = 0, hi = T3.length-1; while (lo < hi) { const m = lo+hi>>1; if (T3[m][0] < x) lo = m+1; else hi = m } const t = T3[lo]; let u = R(), v = R(); if (u+v > 1) { u = 1-u; v = 1-v } L.push([t[1].clone().multiplyScalar(1-u-v).addScaledVector(t[2], u).addScaledVector(t[3], v), t[4]]) } L.top = Math.max(...L.map(q => q[0].y)) })
  K.GATES.forEach((g,i) => { const L = P[g.roof]; if (!L || !g.m) return; const am = .10*(noise(i*7.3, 1)-.5); for (const [q,m] of L) {
    const d = Math.abs(Math.abs(q.x)-g.hw), rp = Math.hypot(d, q.z); if (m.y > .5 && rp < g.r*1.13+.015) continue; const p = q.clone().applyMatrix4(g.m), N = m.clone().transformDirection(g.m); if (N.y < -.2) continue
    const top = m.y > .5, sd = !top && m.y <= .12, f = noise(p.x*2.2+p.y*1.1, p.z*2.2+p.y*1.7)*.76+noise(p.x*8, p.z*8+p.y*6)*.24+(top ? .06 : sd ? -.30+.36*Math.max(sm(.10, .0, q.y), sm(.11, .0, L.top-q.y))+.05*(R()-.5) : .02+.05*sm(.22, .02, q.y))-am; if (f < .53) continue; const k = clamp((f-.53)/(sd ? .07 : .12), 0, 1), r = (sd ? .013+.018*R() : .020+.030*R())*(.5+.7*k)
    F.moss.add(place(p.addScaledVector(N, -.004), N, R()*6.3, [r*(.85+.3*R()), r*(sd ? .38+.25*R() : .55+.45*R()), r*(sd ? 1.1+.5*R() : 1)]), R()*3|0, R(), clamp(noise(p.x*1.1, p.z*1.1)*1.2-.25+(sd ? .25 : 0)+.3*R(), 0, 1), (sd ? .42 : .25)+.5*R(), noise(p.z*2, p.x*2)*(sd ? .5 : 1)); if (k > .8 && R() < .03) F.grass.add(place(p, Y, R()*6.3, .3+.3*R()), 2, R(), .4*R(), .4+.3*R(), .5*R())
  } })
}
const near_w = s => K.at(s).w
// ---- the places, baked into assets/plants/places.bin by tools/plants/bake.mjs (24 bytes each: place, turn, size, 4 numbers, kind). The key holds the code above and all stones it looks at:
// when one of them changes, the file does not fit any more and everything is placed anew (2 s instead of .2 s) until somebody bakes again.
// The sums are compared with a small tolerance: other computers round a little differently.
const stamp = ctx => { let h = 2166136261; for (const f of [gone, build, shapes, crown, walls, roofs, branch, feet, VIEWS, free, spaced, place, wallAt, Probe, View]) { const t = f.toString().replace(/\r/g, ''); for (let i = 0;i < t.length;i++) h = Math.imul(h^t.charCodeAt(i), 16777619) }
  const parts = {code:[h>>>0]}; for (const n of ['rock','road','gates','temple','bigtree']) { const q = parts[n] = [0, 0, 0, 0, 0, 0]; ctx.get(n)?.group?.traverse(o => { if (!o.isMesh) return; const g = o.geometry, p = g.attributes.position, k = 1+.37*((g.index ? g.index.count : 0)%7); q[0]++; q[1] += g.index ? g.index.count : 0; q[2] += p ? p.count : 0; let a = 0; if (p) for (let i = 0;i < p.array.length;i += 1+(p.array.length>>6)) a += p.array[i]*(1+i%3); q[3] += a*k; q[4] += (o.position.x+2*o.position.y+3*o.position.z)*k; if (o.isInstancedMesh) { q[2] += o.count; const m = o.instanceMatrix.array; q[5] += (m[12]+2*m[13]+3*m[14])*k } }) }
  let t = 0; for (let i = 0;i < K.N;i += 8) t += K.arrays.y[i]+K.arrays.x[i]*.07; parts.track = [K.N, t]; return stamp.parts = parts }
const fits = (a,b) => !!a && Object.keys(b).every(k => a[k]?.length === b[k].length && b[k].every((v,i) => Math.abs(v-a[k][i]) < (i < 3 && k !== 'track' ? .5 : .05+2e-6*Math.abs(v))))
function dump(F,key) { const L = Object.keys(F), H = JSON.stringify({key, L:L.map(k => [k, F[k].n])}), n = L.reduce((a,k) => a+F[k].n, 0), h0 = 4+H.length+(4-H.length%4)%4, B = new ArrayBuffer(h0+n*24), D = new DataView(B), m = new T.Matrix4, p = V3(), q = new T.Quaternion, s = V3(); D.setUint32(0, H.length, true); for (let i = 0;i < H.length;i++) D.setUint8(4+i, H.charCodeAt(i)); let o = h0
  for (const k of L) for (let i = 0;i < F[k].n;i++) { const e = i*20, M = F[k].M; m.fromArray(M, e).decompose(p, q, s); D.setFloat32(o, p.x, true); D.setFloat32(o+4, p.y, true); D.setFloat32(o+8, p.z, true); [q.x, q.y, q.z, q.w].forEach((v,c) => D.setInt8(o+12+c, Math.round(v*127))); [s.x, s.y, s.z].forEach((v,c) => D.setUint8(o+16+c, clamp(Math.round((Math.log2(Math.max(v, 1e-4))+9)*19), 0, 255))); for (let c = 0;c < 4;c++) D.setUint8(o+19+c, clamp(Math.round(M[e+16+c]*255), 0, 255)); D.setUint8(o+23, F[k].kind[i]); o += 24 }
  const u = new Uint8Array(B); let t = ''; for (let i = 0;i < u.length;i += 32768) t += String.fromCharCode(...u.subarray(i, i+32768)); return btoa(t) }
async function baked(F,key) { let b; try { const f = await fetch('./assets/plants/places.bin'); if (!f.ok) return false; b = await f.arrayBuffer() } catch { return false }
  const D = new DataView(b), l = D.getUint32(0, true), H = JSON.parse(new TextDecoder().decode(new Uint8Array(b, 4, l))); if (!fits(H.key, key)) { console.info('plants: places.bin is older than the stones, placing anew'); return false }
  let o = 4+l+(4-l%4)%4; const S = new Float32Array(256).map((_,i) => 2**(i/19-9)); for (const [k,n] of H.L) { const M = new Float32Array(n*20), kind = new Uint8Array(n); for (let i = 0;i < n;i++,o += 24) { const e = i*20; let x = D.getInt8(o+12), y = D.getInt8(o+13), z = D.getInt8(o+14), w = D.getInt8(o+15); const g = 1/Math.sqrt(x*x+y*y+z*z+w*w); x *= g; y *= g; z *= g; w *= g; const a = S[D.getUint8(o+16)], c = S[D.getUint8(o+17)], d = S[D.getUint8(o+18)]
    M[e] = (1-2*(y*y+z*z))*a; M[e+1] = 2*(x*y+w*z)*a; M[e+2] = 2*(x*z-w*y)*a; M[e+4] = 2*(x*y-w*z)*c; M[e+5] = (1-2*(x*x+z*z))*c; M[e+6] = 2*(y*z+w*x)*c; M[e+8] = 2*(x*z+w*y)*d; M[e+9] = 2*(y*z-w*x)*d; M[e+10] = (1-2*(x*x+y*y))*d; M[e+12] = D.getFloat32(o, true); M[e+13] = D.getFloat32(o+4, true); M[e+14] = D.getFloat32(o+8, true); M[e+15] = 1; for (let j = 0;j < 4;j++) M[e+16+j] = D.getUint8(o+19+j)/255; kind[i] = D.getUint8(o+23) } F[k].take(n, M, kind) } return true }
export function shapes(g,mo,gc=g,mc=mo,gp=g,st=null) {
  const TU = [
    {n:46, r:.05, len:[.10,.24], droop:1.6, stalks:0}, {n:38, r:.06, len:[.14,.34], droop:2.0, lean:.7, straw:.2, stalks:2, stalkL:[.32,.5]}, {n:52, r:.07, len:[.06,.15], droop:1.1, lean:.8, w:.004, clump:3},
    {n:34, r:.045, len:[.2,.46], droop:2.3, lean:.6, w:.005, straw:.3, stalks:3, stalkL:[.42,.66]}, {n:40, r:.05, len:[.12,.3], droop:1.9, straw:.55, stalks:1, stalkL:[.3,.5], w:.004}
  ]
  const lod = (o,n,seg,w) => ({...o, n:Math.round(o.n*n), seg, w:(o.w || .0045)*w, stalks:seg > 2 ? o.stalks : Math.min(1, o.stalks)})
  const F = {}
  F.grass = new Field('grass', [{g:TU.map((o,i) => GEN.tuft(11+i, {...o, seg:6})), m:g, to:4.2, casc:1}, {g:TU.map((o,i) => GEN.tuft(11+i, lod(o, .46, 3, 1.7))), m:g, to:12, casc:2}, {g:TU.map((o,i) => GEN.tuft(11+i, lod(o, .18, 2, 4))), m:g, to:21, casc:0}, {g:TU.map((o,i) => GEN.tuft(11+i, {...lod(o, .11, 1, 7.5), stalks:0})), m:g, to:55, casc:0}], {ref:.75})
  const ms = o => [1,2,3].map(i => GEN.cushion(i, o))
  F.moss = new Field('moss', [{g:ms({shells:6, n:80, rings:3, sides:9}), m:mo, to:2.9, casc:1}, {g:ms({n:16, shells:3, sides:8, rings:2, cells:16, sw:.06}), m:mo, to:7, casc:0}, {g:ms({n:5, shells:1, sides:6, rings:2, cells:9, sw:.12}), m:mo, to:32, casc:0}], {ref:.085})
  const fe = o => [1,2].map(i => GEN.fern(i, {fronds:7+2*i, ...o}))
  F.fern = new Field('fern', [{g:fe({}), m:g, to:6, casc:3}, {g:fe({cut:1, pairs:13}), m:g, to:15, casc:2}, {g:fe({cut:1, pairs:7, wid:.36}), m:g, to:45, casc:0}])
  F.posy = new Field('posy', [{g:[1,2].map(i => GEN.posy(70+i)), m:g, to:5, casc:1}, {g:[1,2].map(i => GEN.posy(70+i, {low:true, stems:6, leaves:5, size:.016})), m:g, to:22, casc:0}])
  const bu = o => [1,2,3].map(i => GEN.bush(20+i, {flowers:i === 3 ? .07 : 0, ...o}))
  F.bush = new Field('bush', [{g:bu({whorls:900}), m:g, to:5, casc:3}, {g:bu({whorls:430, per:4, leaf:[.047,.024], low:true, twigs:.05}), m:g, to:16, casc:6}, {g:bu({whorls:330, per:3, leaf:[.075,.050], tri:true, twigs:0}), m:g, to:38, casc:4}, {g:bu({whorls:80, per:3, leaf:[.155,.105], tri:true, twigs:0, stems:false}), m:g, to:120, casc:4}], {cone:false})
  F.ivy = new Field('ivy', [{g:[1,2,3].map(i => GEN.curtain(30+i, {})), m:g, to:13, casc:3}, {g:[1,2,3].map(i => GEN.curtain(30+i, {low:true})), m:g, to:80, casc:4}])
  const wa = o => [1,2,3].map(i => GEN.bush(40+i, {wall:true, hang:.5+.45*i, lumps:9, ...o}))
F.wall = new Field('wall', [{g:wa({whorls:950, leaf:[.042,.020]}), m:g, to:7, casc:3}, {g:wa({whorls:450, per:4, leaf:[.064,.034], low:true, twigs:.04}), m:g, to:24, casc:6}, {g:wa({whorls:330, per:3, leaf:[.105,.072], tri:true, twigs:0, stems:false}), m:g, to:90, casc:4}, {g:wa({whorls:72, per:3, leaf:[.22,.16], tri:true, twigs:0, stems:false}), m:g, to:700, casc:0}], {cone:false})
  // shrubs of the great cliff: 2 to 5 m wide, many small leaves in several rounded clouds
  const cw = o => [1,2,3,4].map(i => GEN.bush(60+i, {wall:true, hang:.25+.35*i, lumps:9+2*i, flat:.62, tri:true, twigs:0, stems:false, ...o}))
  F.shrubC = new Field('shrubC', [{g:cw({whorls:4600, per:3, leaf:[.027,.015]}), m:gc, to:48, casc:6}, {g:cw({whorls:1900, per:3, leaf:[.042,.024]}), m:gc, to:105, casc:4}, {g:cw({whorls:420, per:3, leaf:[.085,.052]}), m:gc, to:300, casc:4}], {cone:false, ref:2.4, low:.6})
  // small cherry bushes on the ledges right of the waterfall, as in picture 05
  const ch = o => [1,2].map(i => GEN.bush(90+i, {wall:true, hang:.15+.2*i, lumps:8+2*i, flat:.66, low:true, twigs:0, stems:false, flowers:.88, ...o}))
  F.cherryC = new Field('cherryC', [{g:ch({whorls:3400, per:3, leaf:[.034,.020]}), m:gc, to:80, casc:4}, {g:ch({whorls:1300, per:3, leaf:[.056,.034]}), m:gc, to:300, casc:4}], {cone:false})
  const pi = o => [1,2,3,4,5].map(i => GEN.pine(50+i, {wall:i < 4, pads:i > 3 ? 17 : 15, ...o}))
  F.pine = new Field('pine', [{g:pi({shoots:52, needles:12}), m:g, to:9.5, casc:3}, {g:pi({shoots:42, needles:11, nw:.0036, nl:.043, sides:5}), m:g, to:34, casc:6}, {g:pi({shoots:10, needles:6, nw:.015, nl:.060, sides:4}), m:g, to:110, casc:4}, {g:pi({shoots:4, needles:3, nw:.056, nl:.105, sides:3, low:true}), m:g, to:800, casc:0}], {cone:false})
  // the same again for the great cliff, which hides in its mist until he comes near; only the levels that are needed 40 m away and more
  const cl = (n,k,to,o) => new Field(n+'C', F[n].lv.slice(k).map((l,i) => ({...l, m:n === 'moss' ? mc : gc, to:to[i], casc:l.casc ?? 4})), {ref:0, ...o, cone:F[n].cone})
  F.grassC = cl('grass', 3, [160]); F.mossC = cl('moss', 2, [160]); F.pineC = new Field('pineC', [{g:F.pine.lv[1].g, m:gc, to:62, casc:6}, {g:pi({shoots:24, needles:9, nw:.0065, nl:.048, sides:4}), m:gc, to:135, casc:4}, {g:F.pine.lv[2].g, m:gc, to:300, casc:4}], {ref:2.7, low:.6, cone:false}); F.ivyC = cl('ivy', 1, [150])
  const pl = n => new Field(n+'P', F[n].lv.slice(2).map(l => ({...l, m:gp})), {cone:true}); F.pineP = pl('pine'); F.wallP = pl('wall'); if (st) { const bl = n => [0,1,2,3,4].map(i => block(610+i, n, {pow:3.4, amp:.09, cuts:7, near:.33, far:.52})); F.stone = new Field('stone', [{g:bl(14), m:st, to:9, casc:3}, {g:bl(7), m:st, to:30, casc:6}, {g:bl(3), m:st, to:140, casc:4}], {ref:.55, cone:false}) }   // on the pillars in the clouds
  return F
}
export async function build(ctx) {
  const group = new T.Group, g = green(), mo = mossM(), t00 = performance.now(), R = rng(77)
  const gc = green([150, 215]), mc = mossM([150, 215]); let shr = null; ctx.get('rock')?.group?.traverse(o => { if (o.material?.name === 'cliff') shr = o.material.uniforms.uShr.value })   // the plants on the great cliff come out of the mist together with it
  const F = shapes(g, mo, gc, mc, green([3000, 3500]), await rockMat(ctx, {warm:2, vert:'vI.x=fract(vI.x);'})), tS = Math.round(performance.now()-t00)
  const S1 = gc.uniforms.uShr.value, S2 = mc.uniforms.uShr.value, cliffs = (ctx.get('rock')?.tiles || []).filter(q => q.x.material.name === 'cliff'), mist = () => { if (shr) { S1.set(shr.x-8, shr.y-12); S2.copy(S1) } if (cliffs.length) { const on = cliffs.some(q => q.x.visible); for (const k in F) if (k.endsWith('C')) F[k].group.visible = on } }
  const key = stamp(ctx), fresh = ctx.Q.has('plantbake') || !await baked(F, ctx.film ? key : (({bigtree, ...q}) => q)(key)), TM = {shapes:tS, baked:fresh ? 0 : Math.round(performance.now()-t00)-tS}
  const pr = fresh ? new Probe(ctx) : null; if (fresh) {
  // ---- places beside the road
  const land = (x,z) => { const o = landAt(x, z); return o }, roads = [[0, K.zone('kick1').b, 0, 7], [K.zone('pillarA').a, K.zone('kick2').b, 11, 4]], pil = K.GATES.map(q => { const a = K.at(q.s, -q.hw), b = K.at(q.s, q.hw); return [a.x, a.z, b.x, b.z] })
  const stand = []
  for (const [a,b,pre,post] of roads) for (let s0 = a-pre;s0 < b+post-.01;s0 += 8) {
    // a point beside the road; before its beginning and behind its end it goes straight on
    const at = (s,t) => { const c = clamp(s, a, b-.3), o = K.at(c, t); if (s !== c) { o.x += Math.sin(o.h)*(s-c); o.z -= Math.cos(o.h)*(s-c) } return o }
    const len = Math.min(8, b+post-s0), c = at(s0+4, 0), fw = V3(Math.sin(c.h), 0, -Math.cos(c.h)), pl = a > 0, hill = 1-sm(58, 92, s0), WT = pl ? 9 : mix(12, 7.5, hill), HW = pl || hill > .5 ? 9.6 : 12.4; let v = null; if (pr.any) v = pr.look(V3(c.x, c.y+9, c.z), V3(0, -1, 0), fw, HW, 5, 30, HW > 10 ? 960 : 768, 400)
    const near = pil.filter(p => Math.hypot(p[0]-c.x, p[1]-c.z) < 9 || Math.hypot(p[2]-c.x, p[3]-c.z) < 9)
    const step = .15
    for (let s = s0;s < s0+len;s += step) for (let t = -WT;t < WT;t += step) {
      const out = s < a || s > b, w0 = K.at(clamp(s, a, b-.3)).w; let a0 = out ? .4+.25*Math.abs(t) : Math.abs(t)-w0; if (a0 < -.1 || (!pl && gone(s, t))) continue; const wide = a0 > 3 ? 1 : 0; if (wide && R() > .42) continue
      const o = at(s+(R()-.5)*step, t+(R()-.5)*step); let p, n, road = false
      if (v) { const [i,j] = v.pix(o.x, o.y, o.z); p = v.at(i, j); if (!p || p.y < c.y-6) continue; n = v.nor(i, j, 2); if (!n) continue; road = v.isRoad(i, j); if (out && road) continue }
      else { if (a0 < 0) p = V3(o.x, o.y, o.z), n = V3(...o.n); else { const q = land(o.x, o.z), e = .15; p = V3(o.x, q.y, o.z); n = V3(q.y-land(o.x+e, o.z).y, e, q.y-land(o.x, o.z+e).y).normalize() } }
      let gd = 9; for (const q of near) gd = Math.min(gd, Math.hypot(q[0]-p.x, q[1]-p.z), Math.hypot(q[2]-p.x, q[3]-p.z)); if (gd < .52) continue
      const n1 = noise(p.x*.45+31, p.z*.45), n2 = noise(p.x*1.7, p.z*1.7+9), n3 = noise(p.x*5, p.z*5), up = n.y, edge = Math.max(0, 1-Math.abs(a0-.25)/.9), rr = R()
      if (a0 < -.05) continue
      // moss: thick in patches, thin at their borders
      const md = (n1*.5+n2*.5)*(.80+.35*edge)+.14*(n3-.5)-Math.max(0, .5-up)*.7+(gd < .9 ? .12 : 0), mt = mix(.42, .41, hill); if (md > mt && up > .12) { const k = clamp((md-mt)/.16, 0, 1); if (rr < .40+.45*k) F.moss.add(place(p.clone().addScaledVector(n, -.012), n, R()*6.3, (q => [q*(.85+.3*R()), q*(.6+.5*R()), q])((.045+.075*R())*(.45+.75*k)*(1+.5*hill*k))), R()*3|0, R(), clamp(n1*1.4-.35+.3*R(), 0, 1), .25+.6*R(), clamp(1.2*n2-.3, 0, 1)) }
      // grass
      const low = out && Math.abs(t) < 2.2; const g1 = noise(p.x*1.25+5, p.z*1.25+77), g2 = noise(p.x*.33+40, p.z*.33), gdn = (wide && !pl ? .05*(1-hill) : 0)+g1*.62+n3*.22+g2*.28+(gd < .95 ? .08 : 0)-Math.max(0, .5-up)*.7+.05*hill, gth = mix(pl ? .59 : .575, .60, hill)
      if (gdn > gth && R() < .25+(gdn-gth)*3.2) { const k = clamp((gdn-gth)/.16, 0, 1), dry = clamp(mix(pl ? .55 : .72, .22, hill)+(n1-.5)*.95+(R()-.5)*.35, 0, 1), big = (wide && !pl ? 1.25 : 1)*(.34+.34*R()+.34*k)*mix(.72, .58, hill)*(low ? .5 : 1), ty = R() > .30+.4*k ? 2 : R() < .05*(1-hill) ? 3 : R() < .14 ? 1 : R() < .5*dry+.15 ? 4 : 0; F.grass.add(place(p, n.clone().lerp(Y, .75).normalize(), R()*6.3, big), ty, R(), dry, .3+.45*R(), clamp(hill*.5+(R()-.5)*.5, 0, 1)) }
      else if (hill > .5 && R() < .010 && up > .3) F.grass.add(place(p, n.clone().lerp(Y, .75).normalize(), R()*6.3, .3+.35*R()), R()*5|0, R(), R(), .3+.45*R(), R()*.6)
      // loose stones, half in the ground, in groups
      if (a0 > .4 && up > .3) { const sn = sm(.48, .74, noise(p.x*.62+300, p.z*.62)*.7+noise(p.x*.19+55, p.z*.19)*.3); if (R() < (.0020+.026*sn)*(wide ? 2.4 : 1)*mix(1, .28, hill)) { const z = .17+.22*R()+(a0 > 1.1 ? .80*R()**4 : 0); if (a0 > z*.75+.1) F.stone.add(place(p.clone().addScaledVector(Y, z*.06), n.clone().lerp(Y, .4).add(V3(R()-.5, 0, R()-.5).multiplyScalar(.5)).normalize(), R()*6.3, [z*(.8+.7*R()), z*(.5+.4*R()), z*(.8+.5*R())]), R()*5|0, R(), .35+.45*R(), .3+.5*R(), 0) } }
      if (a0 > .35 && a0 < 3 && up > .5) { const fn = noise(p.x*.55+200, p.z*.55); if (fn > .70 && R() < .03*(fn-.56)*4) F.posy.add(place(p, Y, R()*6.3, .8+.6*R()), R()*2|0, R(), .1, .5+.4*R(), .1) }
      if (hill > .02 && a0 > .35 && up > .45 && n1 > .50 && R() < .012*hill) F.fern.add(place(p, n.clone().lerp(Y, .6).normalize(), R()*6.3, .55+.65*R()), R()*2|0, R(), R()*.4, .35+.4*R(), .4+.5*R())
      if (a0 > (pl ? 1.6 : 1.0) && up > .4 && !(out && Math.abs(t) < 3.2)) { const bn = noise(p.x*.22+90, p.z*.22+3), k = sm(.42, .72, bn); if (R() < (.0003+.0022*k)*(wide ? 1.6 : 1)) F.bush.add(place(p.addScaledVector(Y, -.05), n.clone().lerp(Y, .7).normalize(), R()*6.3, Math.min((.35+.35*R()+.25*k)*.72, (a0-.25)*.9)), R()*3|0, R(), R()*.7, .22+.45*R(), clamp(.35+.8*(n2-.3)+(R()-.5)*.4, 0, 1)) }
    }
    // in the joints between the slabs: moss that swells up, now and then a few blades. Less where the wheels run
    if (v) { const j0 = Math.max(4, Math.floor(v.w/2-(c.w+1.5)/v.px)), j1 = Math.min(v.w-6, v.w-j0); for (let j = 1;j < v.h-2;j += 3) for (let i = j0;i < j1;i += 3) {
      const ii = i+(R()*3|0), jj = j+(R()*3|0), d0 = v.d(ii, jj); if (d0 < 0 || !v.isRoad(ii, jj)) continue; const m = 4, dl = v.d(ii-m, jj), dr = v.d(ii+m, jj), du = v.d(ii, jj-m), dw = v.d(ii, jj+m), e = Math.min(dl > 0 && dr > 0 ? (dl+dr)/2 : 9, du > 0 && dw > 0 ? (du+dw)/2 : 9), jd = (d0-e)*v.depth; if (jd < .022 || jd > .3) continue
      const p = v.at(ii, jj), q = K.locate(p.x, p.y, p.z, s0+4, 7), a0 = Math.abs(q.t)-K.at(q.s).w; if (a0 > .1 || q.s < s0 || q.s >= s0+len) continue; const n1 = noise(p.x*.6+31, p.z*.6), n2 = noise(p.x*2.1, p.z*2.1+9), line = sm(.75, 1.6, Math.abs(q.t))
      if (n1*.6+n2*.4+line*.16 > .53 && R() < .85) { const k = .022+.03*R()+Math.min(.03, jd*.25); F.moss.add(place(V3(p.x, p.y+Math.min(jd*.25, .02)-.006, p.z), Y, R()*6.3, [k, k*(.8+.5*R())*(.55+.45*line), k]), R()*3|0, R(), clamp(n1*1.2-.25+.3*R(), 0, 1), .2+.5*R(), n2) }
      if (R() < .05*line*sm(.46, .68, n2)*(.4+.6*line)) F.grass.add(place(p, Y, R()*6.3, (.26+.30*R())*(.5+.5*line)), R() < .8 ? 2 : 0, R(), .1+.6*n1, .35+.4*R(), R())
    } }
    // the landing: blades and clumps stand on the moss of the front edge, so that it is no smooth strip when the lens rushes over it a hand above the ground
    if (v && pl && s0 < a+4) for (let i = 0;i < 560;i++) { const s = a-1.1+6.2*R(), t = (R()*2-1)*3.5, k = Math.abs(t-.3); if (s < s0 || s >= s0+len || R() < .55*sm(a+1, a+5, s) || k < .75 && s > a-.2) continue; const o = at(s, t), [i2,j2] = v.pix(o.x, o.y, o.z), p = v.at(i2, j2); if (!p || Math.abs(p.y-o.y) > .7) continue; F.grass.add(place(p, Y, R()*6.3, mix(.42, .95, sm(.7, 2.6, k))*(.65+.6*R())), R() < .5 ? 1 : R() < .6 ? 4 : 3, R(), .15+.6*R(), .3+.45*R(), R()*.7) }
    if (!v) stand.push(s0)
  }
  let t1 = t00+tS; const mark = n => { const t = performance.now(); TM[n] = [Math.round(t-t1), F.moss.D?.length]; t1 = t }; mark('strip'); if (pr.any) walls(ctx, pr, F, R); mark('walls'); feet(ctx, F, R); mark('feet'); roofs(ctx, pr, F, R); mark('roofs'); branch(ctx, pr, F, R); mark('branch')
  // the left edge of the ridge from s 77 to 126 is only ankle high: the film looks over it straight down onto the sea of clouds
  { const S = V3(); for (const k of ['grass','fern','bush','wall','pine','stone','posy']) F[k].D = F[k].D.filter(e => { const M = e[0].elements, x = M[12], y = M[13], z = M[14]; if (z > -60 || z < -122) return true; const q = K.locate(x, y, z, 101, 34); if (q.s < 76 || q.s > 127 || q.t > -1.5 || q.t < -11 || q.u < -1.6) return true
    const z0 = S.setFromMatrixScale(e[0]).y, lim = k === 'grass' ? .34 : k === 'fern' ? .40 : k === 'posy' ? .8 : k === 'stone' ? .24 : 0; if (!lim) return false; if (z0 > lim) { if (k === 'stone') return false; const f = lim/z0*(.75+.5*((z0*37.7)%1)); for (let i = 0;i < 12;i++) M[i] *= f } return true }) }
  pr.free(); for (const k in F) F[k].done(); mark('fields'); if (!pr.any && ctx.Q.has('man')) group.add(testGround(g)) }
  for (const k in F) group.add(F[k].group)
  const last = V3(1e9, 0, 0), lf = V3(), f = V3(), p = V3(); let force = 1
  console.info('plants', Object.entries(F).map(([k,q]) => k+' '+q.n).join(', '), Math.round(performance.now()-t00)+' ms')
  const tris = () => Object.entries(F).map(([k,q]) => `${k} ${q.n}: `+(q.cnt || []).map((a,l) => Math.round(a.reduce((x,n,i) => x+n*q.lv[l].g[i].index.count/3, 0)/1000)+'k').join(' | '))
  return {group, F, tris, TM, fresh, parts:stamp.parts, dump:() => dump(F, key), update(t,dt,r) {
    mist(); { const w = r.s > 271 && r.s < 408; if (w !== AWAY) { AWAY = w; force = 1 } }
    ctx.cam.updateMatrixWorld(); p.setFromMatrixPosition(ctx.cam.matrixWorld); ctx.cam.getWorldDirection(f); const v = Math.hypot(r.vx, r.vz); if (v > .5) uDir.value.set(r.vx/v, 0, r.vz/v); else { const o = K.at(r.s); uDir.value.set(Math.sin(o.h), 0, -Math.cos(o.h)) }
    if (force || p.distanceTo(last) > .8 || f.dot(lf) < .985) { force = 0; last.copy(p); lf.copy(f); for (const k in F) F[k].fill(p, f) }
  }}
}
// only for pictures without rock and road
function testGround() {
  const P = [], I = [], W = 60, st = .25, a = 0, b = 184; let n = 0
  for (let s = a;s <= b;s += st) { for (let i = 0;i <= W;i++) { const t = (i-W/2)*.25, o = K.at(s, t); let y = o.y; if (Math.abs(t) > o.w) y = landAt(o.x, o.z).y; P.push(o.x, y, o.z) } n++ }
  for (let j = 0;j+1 < n;j++) for (let i = 0;i < W;i++) { const q = j*(W+1)+i; I.push(q, q+1, q+W+1, q+1, q+W+2, q+W+1) }
  const g = new T.BufferGeometry; g.setAttribute('position', new T.Float32BufferAttribute(P, 3)); g.setIndex(I); g.computeVertexNormals()
  return new T.Mesh(g, mat({side:T.DoubleSide, frag:`float c=fb3(vP*2.),d=fb3(vP*9.);alb=mix(vec3(.10,.085,.065),vec3(.30,.27,.24),c*d*2.);ro=.85;N=G=normalize(vN);N=bump(N,vP,.02*d);`}))
}
