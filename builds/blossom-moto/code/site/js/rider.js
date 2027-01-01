// THE RIDER. Bones: rider_pose.js. Clothes: every key pose has its own folds from a cloth simulation (tools/rider/garment.py), here they are blended limb by limb and shaken by the wind.
// Helmet, boots, gloves: own shapes (tools/rider/helmet2.py, boots.py, gloves2.py). Body under the clothes: MakeHuman base mesh (CC0).
// build(ctx) -> {group, update, body, demo(name)}   demo('crouch') holds one of KEYS, demo(null) lets him ride again. Address option for tests: pose=crouch
import * as T from 'three'
import {mat,U} from './core.js'
import * as K from './track.js'
import {bin} from './tex.js'
import {REAL} from './look.js'
import {WORN,W_JERSEY,W_PANTS,W_HARD} from './rider_worn.js'
import {G_JERSEY,G_PANTS,helm} from './gear.js'
import {Body,Sp,KEYS,HANDLES,hardPlaces,lerpKey,params,eul,V,Q as Qn,cl,mix,ss,RAD,SD,sg} from './rider_pose.js'
const {PI,sin,cos,abs,min,max,exp,sqrt,asin,atan2,acos} = Math, G9 = 9.81
const REG = ['torso','armL','armR','legL','legR']
export async function build(ctx) {
  const group = new T.Group; group.matrixAutoUpdate = false; group.name = 'rider'
  const [skel,H,C,F] = await Promise.all([fetch('./assets/rider/skel2.json').then(r => r.json()), bin('rider/hard2'), bin('rider/cloth2'), folds('./assets/rider/folds2.bin')])
  const B = new Body(skel), NP = F.poses.length, u = {uB:{value:B.M}, tF:{value:F.tex}, tFo:{value:F.ao}, uW:{value:new Float32Array(NP*5)}, uWi:{value:new T.Vector4}, uFt:{value:0}, uDirt:{value:.5}, tWa:{value:tile(0)}, tWb:{value:tile(1)}, uFa:{value:REAL ? new T.Vector4(1.45, 1.35, 1.3, .35) : new T.Vector4(1, 1, 1, 1)}, uBd:{value:new T.Vector4(0, 0, 0, 0)}, lodK:{value:4.5}}
  const film = () => U.uFm.value > .5
  // live, seen from the chase camera: cells of 11 mm are only 2 to 4 points of the picture wide, their outline is off by less than one (369 of 2 million points differ visibly). A little slack at the limit, so that it cannot flicker
  let far = false; const small = () => { const e = group.matrix.elements, c = U.uCam.value; return far = u.lodK.value*(far ? 1.15 : 1)*U.uPx.value*(Math.hypot(c.x-e[12], c.y-e[13]-1, c.z-e[14])-.6) > .011 }
  const add = (g,m,casc=7) => { const o = new T.Mesh(g, m); o.frustumCulled = false; o.userData.casc = casc; group.add(o)
    const L = g.userData.lod; if (L) { g.setDrawRange(...L[0]); let core = null; const pick = (...a) => { core?.apply(o, a); const l = L[a[4] !== m ? (film() ? 0 : 2) : film() ? 0 : small() ? 2 : 1], ge = a[3]; ge.drawRange.start = l[0]; ge.drawRange.count = l[1] }      // three triangle lists: film, live game near, live game far and shadows
      Object.defineProperty(o, 'onBeforeRender', {get:() => pick, set:f => { if (f !== pick) core = f }}) }      // core.js hangs its own hook here, both have to run
    return o }
  // ---- clothes
  const cloth = (name,frag) => add(C[name], mat({name:'rider_'+name, uni:u, side:T.DoubleSide, vdecl:CV(B.n, NP, F.rows, C[name].userData.first), vert:CS(NP), decl:CD, frag}))
  cloth('jersey', JERSEY); cloth('pants', PANTS)
  add(C.neck, mat({name:'rider_neck', uni:u, vdecl:`in vec4 aB,aW;uniform vec4 uB[${B.n*3}];`, vert:SKIN, frag:'alb=vec3(.022);ro=.9;'}))
  // ---- hard parts
  const mh = mat({name:'rider_hard', color:true, uni:u, decl:'uniform float uDirt;'+(REAL ? WORN : ''), frag:HARD, vert:'\n#ifdef DEPTH\np-=n*.003;\n#endif\n'}), hard = (g,left) => { const o = add(g, mh); o.matrixAutoUpdate = false; o.userData.flip = left ? 1 : 0; return o }
  const HP = {helmet:hard(H.helmet)}; SD.forEach(s => { for (const n of ['shaft','foot','glove']) HP[n+s] = hard(H[n], s === 'L') }); const HM = Object.fromEntries(Object.entries(HP).map(([n,o]) => [n, o.matrix]))
  // ---- what the limbs look like in the key poses of the cloth
  const key = F.poses.map(k => { B.solve(params(B, KEYS[k])); return REG.map(r => feature(B, r)) }), wt = u.uW.value
  function dress(dt) {
    REG.forEach((r,i) => { const f = feature(B, r); let s = 0; const w = key.map(k => { let d = 0; for (let j = 0;j < f.length;j++) d += (f[j]-k[i][j])**2; const x = 1/(d+.004)**2.2; s += x; return x }); w.forEach((x,k) => { wt[i*NP+k] = x/s }) })
    hardPlaces(B, HM)
  }
  const move = motion(ctx, B, group)
  return {group, body:B, demo:move.demo, state:move.st, springs:move.S, u, update(t,dt,r) { move.update(t, dt, r); dress(dt); u.uFt.value = move.st.t; u.uBd.value.set(...['eL','eR','kL','kR'].map(n => ss(.25, 1.7, B.ang[n]))); const v = r.v; u.uWi.value.set(ss(4, 26, v), r.air ? 1 : 0, v, 0) }}
}
// shape of a limb as a few numbers: which folds fit
function feature(B,r) {
  const q = (n,p) => { const a = B.D[B.ix[p]].clone().invert().multiply(B.D[B.ix[n]]), k = a.w < 0 ? -1 : 1, an = 2*acos(min(1, abs(a.w))), s = sin(an/2)+1e-9; return [a.x*k*an/s, a.y*k*an/s, a.z*k*an/s] }, s = r.slice(-1)
  if (r === 'torso') { const a = q('chest', 'hips'), l = q('uarmL', 'chest'), R = q('uarmR', 'chest'), h = q('thighL', 'hips'), g = q('thighR', 'hips'); return [...a.map(x => x*1.2), ...l.map(x => x*.35), ...R.map(x => x*.35), h[0]*.3, g[0]*.3] }
  if (r[0] === 'a') return [B.ang['e'+s]*.9, ...q('uarmT'+s, 'chest').map(x => x*.7)]
  return [B.ang['k'+s], ...q('thighT'+s, 'hips').map(x => x*.7)]
}
// file made by tools/rider/pack_all.py -> one float picture: xyz = way of the point from the rest shape, w = normal
async function folds(url) {
  const b = await (await fetch(url)).arrayBuffer(), n = new DataView(b).getUint32(0, true), j = JSON.parse(new TextDecoder().decode(new Uint8Array(b, 4, n))), K_ = j.poses.length, W = 1024, rows = Math.ceil(j.n/W), a = new Float32Array(W*rows*K_*4), s = new Int16Array(b, 4+n, j.n*5*K_), us = new Uint16Array(b, 4+n, j.n*5*K_), k = .2/32767
  for (let p = 0;p < K_;p++) for (let i = 0, o = p*W*rows*4, q = p*j.n*5;i < j.n;i++, o += 4, q += 5) { a[o] = s[q]*k; a[o+1] = s[q+1]*k; a[o+2] = s[q+2]*k; a[o+3] = us[q+3]*4096+us[q+4] }
  const tex = new T.DataTexture(a, W, rows*K_, T.RGBAFormat, T.FloatType); tex.needsUpdate = true
  const o8 = new Uint8Array(W*rows*K_), so = new Uint8Array(b, 4+n+j.n*10*K_); for (let p = 0;p < K_;p++) o8.set(so.subarray(p*j.n, p*j.n+j.n), p*W*rows); const ao = new T.DataTexture(o8, W, rows*K_, T.RedFormat, T.UnsignedByteType); ao.needsUpdate = true; return {...j, rows, tex, ao}
}
// FOLDS AS A TILE. Long soft ridges that taper out, bend a little and run into each other like pulled cloth (k = 0), and the small crumples between them (k = 1). Strokes along v. rg = slope, b = height
export function foldTile(k,S=512) {
  let sd = 7+k*11; const R = () => (sd = sd*16807%2147483647)/2147483647, h = new Float32Array(S*S), P = k ? 1 : 2.5, n = k ? 420 : 34
  for (let i = 0;i < n;i++) {
    const cx = R(), cy = R(), a = k ? R()*PI : (R()+R()-1)*.42, w = k ? .011+.018*R() : .020+.030*R()*R()+.006, L = k ? .06+.15*R() : .16+.20*R(), A = k ? (R() < .5 ? -1 : 1)*(.2+.5*R()) : .45+.55*R(), b = (R()-.5)*(k ? 3 : 1.1), as = .62+.76*R(), ca = cos(a), sa = sin(a), m = L+.08
    for (let y = Math.floor((cy-m)*S);y <= (cy+m)*S;y++) for (let x = Math.floor((cx-m)*S);x <= (cx+m)*S;x++) {
      const dx = (x+.5)/S-cx, dy = (y+.5)/S-cy, v = (dx*sa+dy*ca)/L; if (v*v >= 1) continue
      const e = 1-v*v, q = dx*ca-dy*sa-b*L*L*(v*v-.3), ww = w*(.55+.45*e)*(q > 0 ? as : 1/as), g = q/ww; if (g*g > 9) continue
      h[((y%S+S)%S)*S+(x%S+S)%S] += k ? A*exp(-g*g)*e*sqrt(e) : (A*exp(-g*g)*e*sqrt(e))**P
    }
  }
  for (let i = 0;i < S*S;i++) h[i] = k ? h[i]*.5+.42 : h[i]**(1/P)
  const o = new Uint8Array(S*S*4), M = k ? 30 : 27, c = x => max(0, min(255, Math.round(x)))
  for (let y = 0;y < S;y++) for (let x = 0;x < S;x++) { const i = y*S+x, u = (h[y*S+(x+1)%S]-h[y*S+(x+S-1)%S])*S/2, v = (h[((y+1)%S)*S+x]-h[((y+S-1)%S)*S+x])*S/2; o[i*4] = c(127.5+127.5*u/M); o[i*4+1] = c(127.5+127.5*v/M); o[i*4+2] = c(255*h[i]); o[i*4+3] = 255 }
  return {o, M, S}
}
const tile = k => { const {o,S} = foldTile(k), t = new T.DataTexture(o, S, S, T.RGBAFormat, T.UnsignedByteType); t.wrapS = t.wrapT = T.RepeatWrapping; t.magFilter = T.LinearFilter; t.minFilter = T.LinearMipmapLinearFilter; t.generateMipmaps = true; t.anisotropy = 8; t.needsUpdate = true; return t }
// ---------------------------------------------------------------- shaders
const SKIN = `{mat4x3 bm=mat4x3(0.);for(int i=0;i<4;i++){int j=int(aB[i]+.5)*3;bm+=aW[i]*transpose(mat3x4(uB[j],uB[j+1],uB[j+2]));}p=bm*vec4(p,1.);n=normalize(mat3(bm)*n);}`
const CV = (nb,np,rows,first) => `in vec4 aB,aW,aR;in vec2 aT;uniform vec4 uB[${nb*3}];uniform highp sampler2D tF,tFo;uniform float uW[${np*5}];uniform vec4 uWi;uniform float uFt;out vec3 vR,vT,vS;out vec4 vG;out float vFl,vAo;const int ROWS=${rows},FIRST=${first};
// the wind in the cloth: waves that run from the shoulders to the waist and along the arms
float flut(vec3 q,float t){float a=q.x*11.+2.*sin(q.y*9.+t*3.1),s=q.y*16.+a*.35;return sin(s+t*41.+1.4*sin(a+t*7.3))*.5+sin(s*1.9-a*.8+t*73.)*.3+sin(s*.55+a*1.3+t*23.)*.45;}${REAL ? `
// cloth that bags at elbow, waist and knee: a few soft ridges of 5 to 10 cm that stand still in the cloth and break the outline. k = across the ridges
float bag(vec3 q,vec3 k,float s){float a=dot(q,k)+s+1.5*sin(dot(q,k.zxy)*.42+s*2.1),w=.5+.5*sin(a);return w*w*(.5+.5*sin(dot(q,vec3(17.,8.,21.))+s*3.3));}` : ''}`
const CS = np => `{int id=gl_VertexID+FIRST;ivec2 tc=ivec2(id&1023,id>>10);float r0=1.-aR.x-aR.y-aR.z-aR.w;vec3 dp=vec3(0.),dn=vec3(0.);vAo=0.;
for(int k=0;k<${np};k++){float w=r0*uW[k]+aR.x*uW[${np}+k]+aR.y*uW[${2*np}+k]+aR.z*uW[${3*np}+k]+aR.w*uW[${4*np}+k];if(w<.002)continue;vec4 f=texelFetch(tF,tc+ivec2(0,ROWS*k),0);dp+=w*f.xyz;vAo+=w*texelFetch(tFo,tc+ivec2(0,ROWS*k),0).r;float a=floor(f.w/4096.);vec2 e=vec2(a,f.w-a*4096.)/4095.*2.-1.;vec3 m=vec3(e.x,1.-abs(e.x)-abs(e.y),e.y);float t=max(-m.y,0.);m.x+=m.x>=0.?-t:t;m.z+=m.z>=0.?-t:t;dn+=w*normalize(m);}
vR=position;vT=vec3(uv.x,aT);vG=aR;p+=dp;{float k=mix(-.30,.05,sat(aR.x+aR.y+aR.z+aR.w));n=normalize(dn+k*(dn-n)+n*1e-4);}       // folds a little crisper than the smooth mesh shows them
if(position.y<.41){float c=.528-position.y;p.xz=mix(p.xz,vec2(sign(position.x)*(.153+c*.108),-.032+c*.028),.42*smoothstep(.400,.382,position.y));}      // the hem stays inside the boot
float arm=aR.x+aR.y,leg=aR.z+aR.w,am=arm*smoothstep(.02,.12,uv.x)*smoothstep(.49,.38,uv.x)*.8+(1.-arm-leg)*smoothstep(.1,.7,aT.x)*smoothstep(1.50,1.36,position.y)*(.75+1.1*smoothstep(1.06,.93,position.y));am*=uWi.x*(FIRST==0?.0042:0.);vFl=am;
if(am>1e-5){float e=.012,h=flut(position,uFt);vec3 g=vec3(flut(position+vec3(e,0.,0.),uFt),flut(position+vec3(0.,e,0.),uFt),flut(position+vec3(0.,0.,e),uFt))-h;p+=n*am*(h+.35);n=normalize(n-g/e*am*.8);}${REAL ? `
{float sd_=position.x>0.?1.:-1.,lg=uv.x,A=arm*(.0125*exp(-(lg-.265)*(lg-.265)/.0075)+.0050*smoothstep(.06,.12,lg)*smoothstep(.44,.38,lg))+(1.-arm-leg)*(FIRST==0?.0120*smoothstep(1.16,1.03,position.y)*smoothstep(.915,.945,position.y):0.)+leg*(.0125*exp(-(lg-.405)*(lg-.405)/.0085)+.0045*smoothstep(.10,.20,lg)*smoothstep(.50,.46,lg));
if(A>1e-4){vec3 k=arm>.5?vec3(sd_*58.,-46.,22.):leg>.5?vec3(sd_*20.,86.,31.):vec3(sd_*24.,70.,30.);float s=arm>.5?1.3*sd_:leg>.5?2.2*sd_+.7:.9*sd_*smoothstep(.0,.06,abs(position.x)),e=.006,h=bag(position,k,s);vec3 g=vec3(bag(position+vec3(e,0.,0.),k,s),bag(position+vec3(0.,e,0.),k,s),bag(position+vec3(0.,0.,e),k,s))-h;g-=n*dot(g,n);p+=n*A*h;n=normalize(n-g/e*A*.8);}}` : ''}}
{mat4x3 b2=mat4x3(0.);for(int i=0;i<4;i++){int j=int(aB[i]+.5)*3;b2+=aW[i]*transpose(mat3x4(uB[j],uB[j+1],uB[j+2]));}vS=mat3(modelMatrix)*(mat3(b2)*normal);}      // the way the body faces there, without folds
`+SKIN+`
#ifdef DEPTH
p-=n*(FIRST==0?.006+.010*smoothstep(1.50,1.40,position.y)*max(0.,1.-aR.x-aR.y):.006);
#endif
`      // what throws the shadow is a little thinner: no dots where the sun grazes the cloth
const CD = `in vec3 vR,vT,vS;in vec4 vG;in float vFl,vAo;uniform float uDirt;${REAL ? WORN : ''}
// a woven or knitted face: small height field, fades before it can flicker
float knit(vec2 q){vec2 f=abs(fract(q)-.5);float o=mod(floor(q.x)+floor(q.y),2.);return smoothstep(.46,.10,max(f.x*(1.+.25*o),f.y*(1.25-.25*o)));}
vec2 flat2(vec3 r,vec3 n){vec3 a=abs(n);return a.x>max(a.y,a.z)?r.zy:a.y>a.z?r.xz:r.xy;}
// creases: thin lines where cloth is pressed together, long in one direction. q.x across, q.y along
float crl(float a,float w){float f=fwidth(a),v=w+f*f*1.4;return exp(-a*a/v)*sqrt(w/v);}
float crs(vec2 q,float s){return crl(n3(vec3(q,s))*2.-1.,.024)+.45*crl(n3(vec3(q*2.1+4.,s+7.))*2.-1.,.033);}
uniform sampler2D tWa,tWb;uniform vec4 uFa,uBd;   // uFa: height of long folds, crumples, weave, glow of loose cloth. uBd: how far elbows and knees are bent now (L R L R)
vec2 dH;float oc_;
// q: place in the cloth in metres (folds run along y), qx qy: how it changes from point to point of the picture, per: size of the tile in metres, a: height of the folds
void fold(sampler2D s,float M,vec2 q,vec2 qx,vec2 qy,vec2 per,float a){qx/=per;qy/=per;vec3 t=textureGrad(s,q/per,qx,qy).rgb;vec2 g=(t.rg*2.-1.)*M*a;dH+=vec2(dot(g,qx),dot(g,qy));oc_+=a*(t.b-.42);}
#define FOLD(q,qx,qy,per,a) fold(tWa,27.,q,qx,qy,per,(a)*uFa.x)
#define CRUM(q,qx,qy,per,a) fold(tWb,30.,q,qx,qy,per,(a)*uFa.y)
vec3 bumpd(vec3 N,vec3 P,vec2 d){vec3 a=dFdx(P),b=dFdy(P),r=cross(b,N),s=cross(N,a);float e=dot(a,r);vec3 g=sign(e)*(d.x*r+d.y*s);return normalize(abs(e)*N-g);}
float line(float d,float w,float px){return 1.-smoothstep(w-px,w+px,abs(d));}
`
const COMMON_CLOTH = `ao=mix(.42,1.,min(1.,vAo*1.18));float D=distance(vP,uCam),px=uPx*D*.75;if(!gl_FrontFacing){alb=vec3(.42);ro=.9;}float arm=vG.x+vG.y,leg=vG.z+vG.w,al=vT.x,an=atan(vT.z,vT.y),sd=vR.x>0.?1.:-1.;vec3 Rn=normalize(cross(dFdx(vR),dFdy(vR)));vec2 fq=arm>.5||leg>.5?vec2(al,an*.055):flat2(vR,Rn);
dH=vec2(0.);oc_=0.;vec3 Rx=dFdx(vR),Ry=dFdy(vR);float ax_=dFdx(al),ay_=dFdy(al);vec2 tg=vT.yz/max(1e-4,dot(vT.yz,vT.yz)),an_=vec2(dot(tg,vec2(1.,-1.)*dFdx(vT.zy)),dot(tg,vec2(1.,-1.)*dFdy(vT.zy)));   // turn round the limb without a jump at the seam
float loose=0.,msh=0.;float big=fb3(vR*9.),fin=n3(vR*160.),bz=smoothstep(-.02,.02,vR.z),fz=1.-sat(dot(N,normalize(uCam-vP)));fz*=fz;`
// short fibres at the edge catch light that would otherwise pass: cloth is lighter and softer towards its outline. Light through a sleeve only near the line where the sun leaves it
const FUZZ = `alb=mix(alb,${REAL ? 'min(alb*1.25,vec3(.66,.62,.56))' : 'vec3(.94,.86,.80)'},.16*fz*fz*(1.-blk)*smoothstep(.40,.85,ao));tr=vec3(.006+.34*loose*uFa.w*(1.-blk));cc=.02;`      // cc = .02 tells core.js: this is cloth
// stitched seam: a groove with thread on both sides, the cloth is drawn together beside it. never thinner than a point of the picture, but then paler
const SEAM = (d,w='.0016') => `{float d_=${d},w_=max(${w},px*.60),g_=exp(-d_*d_/(w_*w_))*${w}/w_;hh-=g_*.0016;float th=(1.-smoothstep(.0006,.0012+px,abs(abs(d_)-.0046)))*(1.-smoothstep(.0012,.003,px));hh+=th*.0004;alb*=1.-.36*g_;float pk=exp(-d_*d_/.00030)*(.5+.5*sin(dot(vR,vec3(265.,300.,245.))+big*14.))*(1.-smoothstep(.0035,.008,px));hh+=pk*.0011;}`
// where the sun only grazes the body, folds would cut hard holes of shade into the lit cloth: there they turn softer. And no crest may look much more towards the sun than the body below it, else single crests burn as white splinters in the shade
const GRAZE = `{vec3 S=normalize(vS)*(gl_FrontFacing?1.:-1.);float c=dot(S,uSun),k=${REAL ? '.55' : '.60'}*smoothstep(.70,.20,c)*smoothstep(-.60,-.15,c),m=max(c,0.);N=normalize(mix(N,S,k));G=normalize(mix(G,S,k));N=normalize(N-uSun*max(0.,dot(N,uSun)-m-${REAL ? '.30' : '.24'}));G=normalize(G-uSun*max(0.,dot(G,uSun)-m-${REAL ? '.13' : '.10'}));}`
const JERSEY = COMMON_CLOTH+`
alb=vec3(.872,.790,.790)*(.965+.05*big);ro=.84;float hh=0.,blk=0.,gry=0.;
float fk=1.-smoothstep(.0003,.0008,px);hh+=knit(fq/.0031)*.00022*fk;alb*=1.-.05*fk*(1.-knit(fq/.0031));
float y=vR.y,th=an*sd,R0=.150;
if(arm<.5){
 // light grey side panel, straight, 57 mm wide from the armpit to the hem. Only its rear edge has a thin dark line. Curved dark blades made a waist and a tailcoat
 float dl=(th-1.36)*R0,pn=smoothstep(-px,px,dl)*smoothstep(px,-px,(th-1.74)*R0)*smoothstep(1.395+px,1.395-px,y);gry=max(gry,pn);
 {float w_=.0016,in_=smoothstep(w_+px,w_-px,abs(dl))*min(1.,w_*2./px)*smoothstep(1.400+px,1.400-px,y);blk=max(blk,in_*.9);}
 ${SEAM('dl+.010')}${SEAM('(th-1.74)*R0')}
 if(vR.z>.0){float yk=y-1.418+1.15*vR.x*vR.x;${SEAM('yk')}}
 // hem: a narrow band with two stitches
 float hm=y-(.918+.050*smoothstep(.10,-.11,vR.z)),hb=smoothstep(px,-px,hm-.0095);gry=max(gry,hb*.9);${SEAM('hm-.0230','.0012')}
}
// upper arm: a short dark tab, lying round the outside like the end of a strap. elbow: a cap with its own edge
if(arm>.5){float t=al-.150-.022*an*sd;float tab=smoothstep(px,-px,max(abs(t)-.0030,(abs(an*sd-.25)-.50)*.055));blk=max(blk,tab);
 float ec=length(vec2((al-.262)/.066,an*sd*.055/.040))-1.;ec*=.045;hh+=.0018*smoothstep(.003,-.003,ec);gry=max(gry,smoothstep(px,-px,ec+.002));${SEAM('ec','.0015')}
 ${SEAM('al-.446','.0014')}${SEAM('(abs(an)-2.7)*.045','.0014')}}
${SEAM('(arm-.5)*.085','.0017')}
// folds. Body: a fan out of each armpit, upright ones over the hem, soft ones across where the back bends. Sleeve: slanting round the arm, rings in the bend of the elbow
float calm=(.55+.9*smoothstep(.30,.62,fb3(vR*3.1+4.)))*(1.-.40*gry);
if(arm<.5){vec2 x_=vec2(vR.x,y),xx=vec2(Rx.x,Rx.y),xy=vec2(Ry.x,Ry.y);if(bz<.5){x_.x+=.27;}
 for(int i=0;i<2;i++){float m=i==0?-1.:1.;vec2 d_=vec2(.235-vR.x*m,y-1.415);float r2=dot(d_,d_)+1e-4,r_=sqrt(r2);vec2 dx_=vec2(-Rx.x*m,Rx.y),dy_=vec2(-Ry.x*m,Ry.y);
  vec2 q=vec2(atan(d_.y,d_.x)*.26,r_),qx=vec2((d_.x*dx_.y-d_.y*dx_.x)/r2*.26,dot(d_,dx_)/r_),qy=vec2((d_.x*dy_.y-d_.y*dy_.x)/r2*.26,dot(d_,dy_)/r_);
  FOLD(q+vec2(.13*m+.3*bz,.07*m),qx,qy,vec2(.42,.52),.0019*calm*smoothstep(.04,.10,r_)*smoothstep(.46,.17,r_)*smoothstep(-.10,.05,vR.x*m));}
 FOLD(x_+vec2(.11,.19),xx,xy,vec2(.46,.40),.0042*calm*smoothstep(1.20,1.00,y)*(1.-.9*bz*exp(-vR.x*vR.x/.0030)*smoothstep(1.08,1.02,y)));      // not in the middle over the hem: one short fold there reads as a mark
 FOLD(vec2(y,x_.x).xy+vec2(.05,.31),xx.yx,xy.yx,vec2(.50,.62),.0020*calm*smoothstep(.98,1.10,y)*smoothstep(1.40,1.24,y));
 CRUM(x_,xx,xy,vec2(.34),.0013*calm*smoothstep(1.50,1.05,y));
${REAL ? ` {float m=vR.x<0.?-1.:1.,xa=abs(vR.x);FOLD(vec2(.80*y-.72*xa,.72*y+.80*xa)+vec2(.21*m,.13),vec2(.80*Rx.y-.72*m*Rx.x,.72*Rx.y+.80*m*Rx.x),vec2(.80*Ry.y-.72*m*Ry.x,.72*Ry.y+.80*m*Ry.x),vec2(.38,.50),.0027*calm*bz*smoothstep(.02,.07,xa)*smoothstep(1.39,1.30,y)*smoothstep(1.00,1.12,y));FOLD(vec2(y+.45*abs(vR.x),vR.x)+vec2(.17,.23),vec2(Rx.y+.45*m*Rx.x,Rx.x),vec2(Ry.y+.45*m*Ry.x,Ry.x),vec2(.40,.52),.0026*calm*smoothstep(1.17,1.02,y)*smoothstep(.925,.96,y));}
` : ''} loose=smoothstep(1.06,.93,y);}
else{float sl=sd,q_=an*.055,bn=sd<0.?uBd.x:uBd.y;vec2 x0=vec2(an_.x*.055,ax_),y0=vec2(an_.y*.055,ay_);const float W=.34558;float e_=exp(-(al-.255)*(al-.255)/.0042),in_=.5-.5*cos(an),en=smoothstep(.015,.07,al)*smoothstep(.47,.42,al);
 FOLD(vec2(al*1.05+q_*sl,q_*2.)+vec2(.2*sl,.1),vec2(x0.y*1.05+x0.x*sl,x0.x*2.),vec2(y0.y*1.05+y0.x*sl,y0.x*2.),vec2(W,W*2.),.0052*calm*en*(1.-.45*e_));
 FOLD(vec2(al*1.3-q_*sl,q_)+vec2(.07,.2*sl),vec2(x0.y*1.3-x0.x*sl,x0.x),vec2(y0.y*1.3-y0.x*sl,y0.x),vec2(W),.0034*en*smoothstep(.20,.36,al));
 FOLD(vec2(al*1.5+.02*sin(an),q_)+vec2(.13,.1),vec2(x0.y*1.5,x0.x),vec2(y0.y*1.5,y0.x),vec2(W),.0066*e_*(.25+.75*in_)*(.35+.9*bn));
 CRUM(vec2(q_,al),x0,y0,vec2(W),.0017*calm*en);
 loose=.35+.65*smoothstep(-.2,.6,vT.y*-1.)*smoothstep(.03,.12,al);}
// fine mesh: a panel down the back and the back of the sleeve. From a distance only a slightly darker tone with rows of holes
{float e_=arm<.5?max(abs(vR.x)-.060-.055*smoothstep(1.02,1.38,y),max(y-1.405,.985-y))+(1.-bz):max((abs(abs(an)-1.57)-.62)*.055,max(.045-al,al-.425));msh=smoothstep(px,-px,e_);vec2 q=(arm<.5?vR.xy:vec2(an*.055,al))/vec2(.0092,.0078);q.x+=.5*mod(floor(q.y),2.);float hl=1.-smoothstep(.16,.34,length(fract(q)-.5)),f_=1.-smoothstep(.0030,.0062,px);alb*=1.-msh*mix(.075,.24*hl,f_);hh-=msh*hl*.0004*f_;${SEAM('e_','.0013')}}
// collar and cuffs: ribbed
float col=smoothstep(1.546-px,1.546+px,y)*(1.-step(.5,arm)),cuf=smoothstep(.452-px,.452+px,al)*step(.5,arm);if(col+cuf>0.){float rb=sin(an*(cuf>0.?.030:.058)/.0034*6.2832);hh+=(col+cuf)*rb*.0004*(1.-smoothstep(.0008,.002,px));blk=max(blk,col);}
alb=mix(alb,vec3(.600,.566,.575)*(.97+.06*fin),gry);alb=mix(alb,vec3(.105,.103,.108),cuf);alb=mix(alb,vec3(.021,.021,.023),blk);ro=mix(ro,.78,blk);blk=max(blk,cuf);
alb=mix(alb,vec3(.36,.30,.24),uDirt*.08*smoothstep(.45,.8,big)*(1.-blk));
${REAL ? G_JERSEY+W_JERSEY : ''}${FUZZ}
alb*=1.+.07*uFa.z*(n3(vR*vec3(300.,210.,300.))-.5)+.05*(n3(vR*95.)-.5);ao*=clamp(1.+oc_*${REAL ? '50.,.68' : '55.,.72'},1.06);
N=bumpd(N,vP,dH+vec2(dFdx(hh),dFdy(hh)));${GRAZE}if(uFm<.5){ao=mix(ao,1.,.10);alb*=.85;}`      // live has no sky maps: cavities darker, white calmer, so that he looks as in film
const PANTS = COMMON_CLOTH+`
alb=vec3(.852,.768,.768)*(.965+.05*big);ro=.70;float hh=0.,gry=0.,blk=0.;float dkg=0.,y=vR.y,z=vR.z,ax=abs(vR.x);
float fk=1.-smoothstep(.0004,.0011,px);{vec2 g=abs(fract(fq/.0052)-.5);hh+=(smoothstep(.40,.49,g.x)+smoothstep(.40,.49,g.y))*.00020*fk;}
float out_=vT.y,bk=vT.z*sd,a_=an*sd;              // out_: 1 outside -1 inside of the leg; a_: 0 outside, + round to the back
float back=z>.0?1.:0.;
// angle round the axis of the leg, also above the crotch: 0 outside, half pi back, pi inside. lq = distance from the edge of a panel in metres
float ta=atan(z+.012,ax-.113-.098*(.93-y));if(ta<-1.57)ta+=6.2832;const float RL=.092;
// one grey saddle: as wide as the seat, runs down the back of the thigh to the inside of the knee. Straight edge with dark piping that widens to the knee. No seam in the middle
float te=1.02+.95*smoothstep(.95,.50,y),d0=min((ta-te)*RL,(3.95-ta)*RL),sa_=min(d0,.968-y);gry=smoothstep(-px,px,sa_);
{float pw=.0026+.0016*smoothstep(.74,.55,y),pp=smoothstep(px,-px,abs((ta-te)*RL+pw)-pw)*smoothstep(.968+px,.968-px,y)*smoothstep(.455,.475,y);blk=max(blk,pp*.95);hh+=pp*.0007;${SEAM('(ta-te)*RL+.0115+2.*pw','.0014')}}
// stretch ribs over the top of the seat, closed by a curved seam
float yo=step(0.,sa_)*smoothstep(px,-px,.868+.9*ax*ax-y),rf=1.-smoothstep(.0012,.0028,px);hh+=yo*sin(y/.0105*6.2832)*.0019*rf;dkg=max(dkg,yo*.75);{float d2=(y-.868-.9*ax*ax)+(1.-step(0.,sa_));${SEAM('d2','.0018')}}
// behind the knee: ribs as well. inside of the knee: a dark leather patch that grips the tank
float kb=max(abs(y-.545)-.062,abs(ta-1.75)*RL-.066),kb_=smoothstep(px,-px,kb);hh+=kb_*sin(y/.0115*6.2832)*.0022*rf;gry=max(gry,kb_);dkg=max(dkg,kb_*.75);${SEAM('kb','.0016')}
float gp=max(abs(y-.525)-.105,abs(ta-3.55)*RL-.062),gp_=smoothstep(px,-px,gp);dkg=max(dkg,gp_*1.6);gry=max(gry,gp_);${SEAM('gp-.004','.0015')}
if(leg>.5){
 // one thin dark line along the outside from the hip to the boot
 float ln_=smoothstep(px,-px,abs((ta-.16-.10*smoothstep(.90,.45,y))*RL)-.0030)*smoothstep(.935,.925,y)*smoothstep(.405,.415,y);gry=max(gry,ln_*.8);
 // over the knee: bellows of stretch cloth, front and outside. hard knee cup below it
 float e=max(abs(al-.352)-.030,(abs(a_+.75)-.80)*.075),kn=smoothstep(px,-px,e);hh+=kn*(abs(fract(al/.0105)-.5)*2.-.5)*.0018*(1.-smoothstep(.003,.007,px));gry=max(gry,kn*.55);${SEAM('e','.0015')}
 float cup=max(abs(al-.455)-.066,(abs(a_+1.3)-.72)*.075);hh+=.0030*smoothstep(.005,-.005,cup);gry=max(gry,smoothstep(px,-px,abs(cup+.006)-.0022));${SEAM('cup','.0015')}
}
// folds: slanting from the crotch over the thigh, rings behind the knee and over the boot
{float calm=.55+.9*smoothstep(.30,.62,fb3(vR*3.3+9.));const float W=.56549;float bn=sd<0.?uBd.z:uBd.w;
if(leg>.5){float q_=an*.090,kn_=exp(-(al-.425)*(al-.425)/.0060),en=smoothstep(.0,.10,al);vec2 x0=vec2(an_.x*.090,ax_),y0=vec2(an_.y*.090,ay_);
 FOLD(vec2(al*1.1-q_*sd,q_)+vec2(.2*sd,.1),vec2(x0.y*1.1-x0.x*sd,x0.x),vec2(y0.y*1.1-y0.x*sd,y0.x),vec2(W,W),.0072*calm*en*smoothstep(.44,.30,al));
 FOLD(vec2(al*1.7+.02*sin(an),q_)+vec2(.3,.17*sd),vec2(x0.y*1.7,x0.x),vec2(y0.y*1.7,y0.x),vec2(W),(.0085*kn_*(.45+.55*sin(an*sd))*(.3+.8*bn)+.0070*smoothstep(.47,.54,al)));
 CRUM(vec2(q_,al),x0,y0,vec2(W*.5),.0019*calm*en);}
else{CRUM(vec2(vR.x,y),vec2(Rx.x,Rx.y),vec2(Ry.x,Ry.y),vec2(.34),.0018*calm);
 vec2 d_=vec2(ax-.010,y-.842);float r2=dot(d_,d_)+1e-4,r_=sqrt(r2),m=sign(vR.x);vec2 dx_=vec2(Rx.x*m,Rx.y),dy_=vec2(Ry.x*m,Ry.y);
 FOLD(vec2(atan(d_.x,-d_.y)*.16,r_)+vec2(.2*sd,0.),vec2((-d_.y*dx_.x+d_.x*dx_.y)/r2*.16,dot(d_,dx_)/r_),vec2((-d_.y*dy_.x+d_.x*dy_.y)/r2*.16,dot(d_,dy_)/r_),vec2(.38,.46),.0040*smoothstep(.03,.07,r_)*smoothstep(.30,.10,r_));}}
// belt with a tab at the back
float be=smoothstep(1.018-px,1.018+px,y);{float eb=be*back*smoothstep(.105,.095,ax);hh+=eb*sin(vR.x/.0062*6.2832)*.0009*(1.-smoothstep(.0015,.004,px));}${SEAM('y-1.0165','.0022')}${SEAM('y-1.046','.0012')}
{float tab=smoothstep(.034+px,.034-px,ax)*smoothstep(.0075+px,.0075-px,abs(y-1.033))*back;alb=mix(alb,vec3(.30),tab);}
alb=mix(alb,vec3(.560,.530,.536)*(.94+.12*fin)*(1.-.24*min(dkg,1.8)),gry);ro=mix(ro,.92,gry);alb=mix(alb,vec3(.022),blk);
float dl=uDirt*(.03+.40*smoothstep(.62,.40,y))*smoothstep(.35,.75,big+.12*fin);alb=mix(alb,vec3(.30,.235,.175),dl*.55*(1.-blk*.5));
${REAL ? G_PANTS+W_PANTS : ''}${FUZZ}
alb*=1.+.07*uFa.z*(n3(vR*vec3(260.,200.,260.))-.5)+.05*(n3(vR*90.)-.5);ao*=clamp(1.+oc_*${REAL ? '42.,.64' : '45.,.70'},1.06);
N=bumpd(N,vP,dH+vec2(dFdx(hh),dFdy(hh)));${GRAZE}if(uFm<.5){ao=mix(ao,1.,.10);alb*=.85;}`      // live has no sky maps: cavities darker, white calmer, so that he looks as in film
const HARD = `int id=int(vC.r*255.+.5);float D=distance(vP,uCam),px=uPx*D;vec3 p=vO;float big=fb3(p*21.),fin=n3(p*260.),f1=1.-smoothstep(.0010,.004,px);
float sc=smoothstep(.86,.98,n3(vec3(p.x*190.,p.y*900.+p.z*260.,p.z*70.)))*smoothstep(.45,.75,big)*f1;
if(id<2){alb=vec3(.87,.825,.795);ro=.30;cc=.85;cc*=1.-sc*.6;alb=mix(alb,vec3(.36,.29,.22),uDirt*.05*smoothstep(.5,.8,big));}
else if(id==2){alb=vec3(.020);ro=.85;N=bump(N,vP,(fin-.5)*.0005*f1);}
else if(id==3){alb=vec3(.480,.476,.490)*(.94+.10*big);ro=.86;float k=sin(atan(p.x,p.z)*.13/.0036*6.2832);N=bump(N,vP,k*.00022*f1);alb=mix(alb,vec3(.03),smoothstep(-.034,-.044,p.z));}      // strap of the goggles: light grey, a dark one reads as a visor from behind. Black inside the opening for the eyes, so that this stays one shape
else if(id==7){vec2 q=vec2(atan(p.x,p.z)*.13,p.y)/.0052;q=vec2(q.x+q.y,q.x-q.y);alb=mix(vec3(.30,.295,.30),vec3(.10),smoothstep(.20,.36,min(abs(fract(q.x)-.5),abs(fract(q.y)-.5)))*f1);ro=.7;}
else if(id==8){alb=vec3(.20,.198,.206);ro=.42;}
else if(id==4){alb=vec3(.030);ro=.42;}
else if(id==5){alb=vec3(.035,.022,.030);ro=.06;cc=1.;met=.35;alb=mix(vec3(.30,.13,.05),vec3(.10,.09,.28),smoothstep(-.09,.09,p.x+p.y));}
else if(id==6){alb=vec3(.10);met=1.;ro=.35;}
else if(id==10||id==11){alb=vec3(.82,.80,.77);ro=.42;cc=.35*(1.-sc);float low=id==11?1.:smoothstep(.16,.0,p.y),gb=0.,dk=0.,gv=0.,w=px*.8;
	 // white plates on grey leather, dark bellows, slots and piping at the calf
	 if(id==10){float s1=.066*atan(p.x,.012-p.z),s2=.066*atan(p.x,p.z-.012),h1=.040+.018*smoothstep(.082,.130,p.y)-.008*smoothstep(.285,.312,p.y),h2=.028+.014*smoothstep(.098,.170,p.y)-.006*smoothstep(.170,.262,p.y);
	  float e1=max(abs(s1)-h1,max(.082-p.y,p.y-.312)),e2=max(abs(s2)-h2,max(.098-p.y,p.y-.262)),e=min(e1,e2);gb=smoothstep(-w,w,e-.001);gv=max(gv,(1.-smoothstep(.0012,.0012+w*1.4,abs(e2-.0022)))*.0016/(.0012+w*.7));
	  gb=max(gb,smoothstep(w,-w,max(abs(s2)-.017,abs(p.y-.180)-.030)));dk=max(dk,smoothstep(.084+w,.084-w,p.y)*.40);{float in_s=smoothstep(.058-w,.058+w,s1)*smoothstep(.158+w,.158-w,s1),yb=1.;yb=min(yb,abs(p.y-.276-.10*(s1-.066)));yb=min(yb,abs(p.y-.196-.10*(s1-.064)));yb=min(yb,abs(p.y-.112-.06*(s1-.058)));float sb_=smoothstep(w,-w,yb-.0078)*in_s;dk=max(dk,sb_*.95);gv=max(gv,smoothstep(w,-w,abs(yb-.0092)-.0010)*in_s*.6);}dk=max(dk,smoothstep(w,-w,max(abs(s2)-.012,abs(p.y-.283)-.011))*.9);}
	 else{float he=.018+.35*(p.y+.04)-p.z,to=p.z+.158+.25*(p.y+.06)-6.*p.x*p.x;gb=smoothstep(-w,w,min(he,to));gv=max(gv,(1.-smoothstep(.0012,.0012+w*1.4,abs(he-.010)))*.0016/(.0012+w*.7));gv=max(gv,smoothstep(w,-w,max(abs(p.y+.030)-.0025,.012-p.z+.03)));dk=max(dk,smoothstep(-.040,-.020,p.y+.35*(p.z+.05))*smoothstep(.0,-.02,p.z)*smoothstep(-.085,-.065,p.z)*.62);}
	 alb=mix(alb,vec3(.60,.585,.565),gb*.9);ro=mix(ro,.72,gb);cc*=1.-gb*.8;alb*=1.-.60*min(gv,1.);ao*=1.-.3*min(gv,1.);alb=mix(alb,vec3(.040,.040,.042),dk);ro=mix(ro,.65,dk);cc*=1.-dk;
 if(id==10&&p.x<-.030){float in_=smoothstep(-.036,-.042,p.x)*smoothstep(.05,.06,p.y)*smoothstep(.27,.26,p.y);alb=mix(alb,vec3(.16,.155,.15),in_);ro=mix(ro,.9,in_);cc*=1.-in_;}
 float du=uDirt*(.10+.55*low)*smoothstep(.30,.75,big+.15*fin);alb=mix(alb,vec3(.29,.225,.165),du*.75);ro=mix(ro,.9,du);cc*=1.-du;}
else if(id==12||id==14){alb=vec3(.022);ro=.55;if(id==12&&p.y>.299){alb=vec3(.30,.285,.275);ro=.85;}}
else if(id==13){alb=mix(vec3(.028),vec3(.20,.155,.115),uDirt*.55*smoothstep(.3,.7,big));ro=.88;}
else if(id==15){alb=vec3(.045);ro=.40;}
else if(id==16){alb=vec3(.42);met=.85;ro=.34;}
else if(id==17){alb=vec3(.60);met=1.;ro=.30;}
else if(id==20){alb=vec3(.024,.024,.025);ro=.78;vec2 q=vec2(p.x+p.y*.5,p.z+p.y*.5)/.0026;N=bump(N,vP,knit2(q)*.00025*(1.-smoothstep(.0006,.0016,px)));}
else if(id==21){alb=vec3(.030);ro=.6;}
else if(id==23){alb=vec3(.82,.805,.78);ro=.34;cc=.6;}
	else if(id==24){alb=vec3(.026);ro=.82;N=bump(N,vP,(fin-.5)*.0004*f1);}
	else if(id==22){alb=vec3(.045);ro=.48;}
${REAL ? helm(W_HARD) : ''}if(uFm<.5){ao=pow(ao,1.6);alb*=.86;}`.replace('knit2(q)', '(smoothstep(.45,.1,abs(fract(q.x)-.5))*smoothstep(.45,.1,abs(fract(q.y)-.5)))')
// ---------------------------------------------------------------- how he moves
function motion(ctx,B,group) {
  const S = {}, sp = n => S[n] ||= new Sp, st = {t:0, init:0, demo:ctx.Q.get('pose') || null, vf:V(), v0:V(), p0:V(), q0:Qn(), om:0, hq:Qn(), hx:Qn()}
  const m1 = new T.Matrix4, m2 = new T.Matrix4, q = Qn(), qi = Qn(), v1 = V(), v2 = V(), PEG = HANDLES.pegs[0].y, X1 = V(1, 0, 0), Y1 = V(0, 1, 0), Z1 = V(0, 0, 1)
  const inBike = (o,inv) => { o.updateWorldMatrix(true, false); m2.multiplyMatrices(inv, o.matrixWorld); const p = V(), r = Qn(); m2.decompose(p, r, v2); return {o:p, q:r} }
  const zB = K.ZONES.find(z => z.id === 'branchB')
  const crisp = K.ZONES.filter(z => z.crisp), gaps = K.ZONES.filter(z => z.kind === 'gap')
  function handles() {
    const bk = ctx.get('bike'); if (!bk?.grips || !bk.root) return null
    bk.root.updateWorldMatrix(true, false); m1.copy(bk.root.matrixWorld).invert(); const g = bk.grips.map(o => inBike(o, m1)), p = bk.pegs.map(o => inBike(o, m1).o); return {grips:g, pegs:p}
  }
  const done = (p,H) => { B.solve(p); B.gr = {}; SD.forEach((s,i) => { B.gr[s] = {o:H.grips[i].o, q:H.grips[i].q.clone().multiply(Qn().setFromAxisAngle(X1, p.ga[s]))} }) }
  function update(t,dt,r) {
    const bk = ctx.get('bike'), H = handles() || HANDLES
    if (H !== HANDLES) group.matrix.copy(bk.root.matrixWorld); else group.matrix.compose(v1.set(r.x, r.y, r.z), q.set(...r.q), v2.set(1, 1, 1))
    group.matrixWorldNeedsUpdate = true
    if (st.demo) { const k = KEYS[st.demo]; done(params(B, {...k, hip:[k.hip[0], k.hip[1]+(H.pegs[0].y+H.pegs[1].y)/2-PEG, k.hip[2]]}, H), H); return }
    const live = ctx.ride?.auto === false      // somebody rides himself: his keys move the body. In the film the road ahead does
    const first = !st.init || abs(r.s-st.s) > 3; st.init = 1; st.s = r.s; st.t += dt; q.set(...r.q); qi.copy(q).invert()
    const to = (n,x,w,z=1) => first ? sp(n).set(x) : sp(n).to(x, w, dt, z)
    // the weight he feels, in the bike's space (y: 1 = standing still, 0 = flying, 3 = landing; z: + pushes him back)
    v1.set(r.vx, r.vy, r.vz); if (first) st.vf.copy(v1); const k = 1-exp(-26*dt); v2.copy(v1).sub(st.vf).multiplyScalar(26); st.vf.addScaledVector(v2, k/26); v2.negate(); v2.y -= G9; v2.multiplyScalar(1/G9).applyQuaternion(qi)
    const gy = to('gy', cl(-v2.y, -1, 7), 40), gz = to('gz', cl(v2.z, -1.6, 1.6), 9), gx = to('gx', cl(v2.x, -1.5, 1.5), 9)
    // his hips have their own mass and stand on the springs of his legs, which stand on the pegs: when the bike changes its speed (landing), they first go on with the old one.
    // hy = place of the hips in the bike's space against the key pose. Speed of the root itself (r.vy is the speed of the chassis). Half of the push before and half after the exact step: right for any dt
    const pg = (H.pegs[0].y+H.pegs[1].y)/2-PEG, vr = first ? v1.clone() : V(r.x, r.y, r.z).sub(st.p0).divideScalar(max(dt, 1e-5)), dvb = first || st.set ? 0 : vr.clone().sub(st.v0).applyQuaternion(qi).y+G9*(Y1.clone().applyQuaternion(q).y-1)*dt, sh_ = sp('hy'), tl_ = r.air ? 9 : r.landT ?? 9, up_l = ss(.12, .24, tl_)*ss(.95, .55, tl_); st.v0.copy(st.set ? v1 : vr); st.p0.set(r.x, r.y, r.z)
    if (first) sh_.set(pg); else { const lv = live && tl_ < .3 ? -6.5 : -99; sh_.v = max(sh_.v-dvb/2, lv); sh_.to(pg, r.air ? 13 : 10.5+9.5*up_l, dt, .68); sh_.v = max(sh_.v-dvb/2, lv) }      // lv: a player lands at up to 17 m/s, his muscles brake the fall: never faster than 6.5 m/s into the knees
    const rel = sh_.x-pg, hy = rel < 0 ? -.29*Math.tanh(-rel/.29) : .25*Math.tanh(rel/.25), pit0 = -min(hy, 0)*42, pit = to('pf', pit0, 15, .62), nod = to('nod', pit, 15, .62), py = pg
    // the same for turning: when stones make the bike nod, his body does not nod with it (angle of the body against the bike, round the pegs)
    const dq = st.q0.clone().invert().multiply(q), om = first ? 0 : 2*dq.x*(dq.w < 0 ? -1 : 1)/max(dt, 1e-5), dom = first || st.set ? 0 : om-st.om, tp_ = sp('tp'); st.q0.copy(q); st.om = om
    if (first) tp_.set(0); else { tp_.v -= dom/2; tp_.to(0, 10, dt, .8); tp_.v -= dom/2 }
    const tp = .16*Math.tanh(tp_.x/.16)
    // where he is in the ride
    const v = r.v, s = r.s, zc = crisp.find(z => s >= z.a-6 && s < z.b), gp = gaps.find(z => s >= z.a && s < z.b), air = r.air ? 1 : 0
    const prK = cl(r.pre || 0, 0, 1)
    const dl = zc && !live ? zc.b-s : 99, pre = zc ? ss(.62, .30, dl/max(8, v))*(1-ss(.24, .09, dl/max(8, v))) : 0, pop = zc ? ss(.21, .06, dl/max(8, v)) : 0, tl = air ? min(r.toLand ?? 9, gp ? (gp.b-s)/max(8, v) : 9) : 9
    const fly = to('air', air, 12), cr = to('cr', max(pre, prK, (r.crouch || 0) > 0 ? r.crouch*.7*(1-.7*ss(1.1, .6, tl_)) : 0), live ? prK ? 20 : 34 : 14), pp = to('pop', max(pop, live && !air ? cl(-1.4*(r.crouch || 0)-.15, 0, 1)*(1-prK) : 0, air*ss(.62, .26, r.airT)*(live ? .55+.45*(r.hop || 0) : 1)), live ? 24 : 17), rea = to('reach', air*ss(.72, .34, tl), 9), go = to('go', max(ss(6, 14, v), .12*ss(3, 9, r.slip || 0)), 4.5)
    // ---- he works. br: brakes, ant: the curve that comes in half a second (+ = to the right), wi: small corrections that never stop, str: stretched tall out of the ramp, lnd: legs long before the ground
    const bd = x => { const a = K.at(cl(x-2, 0, K.LEN-2)), b = K.at(cl(x+2, 0, K.LEN-2)), A = a.f, C = b.f, R_ = K.at(cl(x, 0, K.LEN-2)).r; return ((C[0]-A[0])*R_[0]+(C[1]-A[1])*R_[1]+(C[2]-A[2])*R_[2])/4 }, A0 = new Array(3)
    const prS = to('prS', prK, 26), near = (1-air)*ss(3, 9, v), br = to('br', cl((r.brake || 0)*(live ? 1.25 : 2.1), 0, 1)*near, live ? 24 : 9)
    // BODY BEFORE BIKE. ld: where he throws his weight (+ = right). A quick part that answers the key in the first picture and a slow part that only a held key fills, so a tap stays small
    const L0 = r.lead !== undefined ? cl(r.lead, -1, 1)*(live ? mix((1-air)*(.3+.7*ss(.5, 6, v)), .4, fly) : near) : near ? cl(bd(s+v*.35)*v*v/G9*.8, -1, 1)*near : 0
    const lq = to('lq', L0, mix(live ? 12 : 9, live ? 30 : 15, ss(.02, .25, abs(L0))), .72), ls = to('ls', L0, 9), ld = .62*lq+.38*ls, lb = cl((r.lean || 0)/.85, -1, 1)*(1-fly), am = live ? 1.3 : 1, ant = am*cl(ld-.5*lb, -1.1, 1.1), hx_ = am*cl(ld-lb, -1.1, 1.1), led = ld*(live ? .80 : .62)
    // gas and brake under his own weight: a push when the key bites, less of it while he holds on
    const gq = to('gq', cl(r.throttle || 0, 0, 1)*near, live ? 26 : 12), gs = to('gs', cl(r.throttle || 0, 0, 1)*near, 3.5), gas = (.38*gq+.80*(gq-gs))*(live ? 1 : .6)
    // the blow of a landing: deepest after .11 s, up again after .38 s, a little too high, then quiet. A pure function of the time since the landing
    const lT = air ? 9 : r.landT ?? 9, blow = lT < 1.2 ? exp(-6.43*lT)*sin(8.27*lT)/.389 : 0, hit = to('hit', blow*(1-exp(-max(0, (r.landV || 0)*(live ? 1 : 2)-.5)/3)), live ? 45 : 55), bad = to('bad', lT < 1.2 ? blow*(1-(r.landQ ?? 1))*cl((r.landP || 0)/.22, -1, 1) : 0, 42), wob = (r.wob || 0)*(1-fly), sk = hit*(1-.7*max(0, -bad))
    // the rear slides (+ = nose right of the way)
    const dr = r.drift || 0, sld = to('sld', Math.sign(dr)*ss(.8, 3.5, r.slide || 0)*ss(.07, .30, abs(dr))*(1-air), 11)
    const tw = st.t, wv = (a,b,c,p) => .5*sin(tw*a+p)+.3*sin(tw*b+1.7*p+.6)+.2*sin(tw*c+2.3*p+2.1), act = .35+.65*ss(2, 14, v), wx = wv(2.9, 4.7, 7.9, .4)*act, wy = wv(3.7, 6.1, 9.3, 2.2)*act, wz = wv(2.3, 4.1, 6.7, 4.4)*act
    const isF = gp && gp.id === 'flip', fl = to('flip', isF ? air*ss(.10, .55, r.airT) : 0, 9)
    // how the bike lies under him: thrown to the side (yaw) and leaned (roll), measured, so it is right whatever the ride does
    const vd = v1.lengthSq() > 4 ? v1.clone().normalize().applyQuaternion(qi) : V(0, 0, -1), yaw = to('yaw', cl(asin(cl(vd.x, -1, 1)), -1.1, 1.1)*(1-fl), 14), rx = v2.set(1, 0, 0).applyQuaternion(q).y, roll = to('roll', cl(asin(cl(rx, -1, 1)), -1, 1)*(1-fl), 12), wh = cl(abs(yaw)/.7, 0, 1)*fly
    // ---- the pose
    let P = lerpKey(KEYS.stand, KEYS.attack, go); P = lerpKey(P, KEYS.low, cl(cr*.95, 0, 1)); P = lerpKey(P, s > 800 ? KEYS.pull : KEYS.tall, cl(pp*.92, 0, 1)); P = lerpKey(P, KEYS.reach, cl(fly*.25*(1-wh)*(1-rea), 0, 1)); if (fl > .001) P = lerpKey(P, KEYS.flip, fl)
    const en_ = isF ? ss(3.3, 4.75, r.flip || 0) : 0; if (en_ > 0) P = lerpKey(P, KEYS.end, en_)
    // the bike thrown to the side in the air: he stays facing the way he flies, one arm long, the other elbow high
    const wk = fly*ss(.25, .8, abs(yaw))*(1-fl)*(1-.8*rea); if (wk > .001) P = lerpKey(P, yaw < 0 ? KEYS.whipR : KEYS.whipL, wk); P = lerpKey(P, KEYS.land, cl(rea*.95, 0, 1))
    // in the air the bike tips under him: his back stays where it was against the horizon, he sits back and pushes the nose away
    const dn = to('dn', cl(asin(cl(-v2.set(0, 0, -1).applyQuaternion(q.set(...r.q)).y, -1, 1)), -.30, .75)*(1-fl)*air, 9)
    const dk = dn*(1-.65*wk)*(1-.55*rea); P.pel[0] -= 50*dk; P.sp[1][0] -= 6*dk; P.hip[1] -= .27*abs(dk)*(1-pp); P.hip[2] -= .09*max(0, dk); P.el = [P.el[0], P.el[1]+.10*max(0, dn), P.el[2]]
    const n = (f,a) => sin(st.t*f*6.283+a), rough = (1-fly)*ss(1, 20, v), en = .0006+.0010*(r.throttle || 0)
    const buzz = en*(n(31, 0)+n(43.7, 1)), sh = rough*(.0032*n(5.3, 0)+.0024*n(8.9, 2)+.0014*n(14.3, 4)), br_ = .004*n(.31, 0)*(1-ss(0, 6, v))
    P.hip[1] += hy+buzz*.4+sh+py-.03*fly*(1-rea)*(1-pp); P.hip[2] += .045*gz*(1-fl)+.10*max(0, -hy); P.hip[0] += -.03*gx+rough*.004*n(2.3, 1)
    P.pel[0] += pit*.55-8*gz+sh*90; P.sp[0][0] += pit*.12; P.sp[1][0] += pit*.15-1.5*gz+br_*200; P.sp[2][0] += pit*.10+br_*150
    // full throttle from standing still: the rear sits down and the nose comes up, he stays upright over the pegs instead of tipping back with the bike
    const sq = to('sq', cl(((r.susR || 0)-(r.susF || 0)-.05)/1.48, 0, .12)*(1-fly), 12); P.hip[2] -= .95*sq; P.hip[1] += .10*sq; P.pel[0] += sq/RAD*.12
    const crv = to('crv', cl(abs(roll)*1.5, 0, 1)*(1-fly), 7)
    // brake: pushed forward and up against the bars, arms bent. Gas: back and low, arms long. Before a curve the whole body goes in, then the bike lies down under him and the hips slide back over the saddle
    const wg = (1-fly)*(1-.6*cr), wa = fly*(1-fl)*(1-rea)
    P.hip[2] += -.115*br+.125*gas+wg*.020*wz; P.hip[1] += .055*br*(1-.8*crv)-.065*max(0, gas)+wg*.022*wy-wa*.016*wy; P.pel[0] += -4*br-1.5*gas+wg*2.2*wz; P.sp[1][0] += 2*br-2*gas; P.sp[2][0] += 4*br-3*gas
    P.hip[0] += .080*hx_+wg*.026*wx+wa*.014*wz; P.hip[1] -= .018*abs(ant); P.pel[1] += 6*ant+wg*2.4*wx; P.sp[1][1] += 7*ant+wg*1.6*wx; P.sp[2][1] += 8*ant; P.pel[2] -= 4*ant; P.sp[1][2] -= 7*ant; P.sp[2][2] -= 7*ant; P.pel[2] += wa*2.5*wx; P.sp[1][1] += wa*2*wz
    if (live) { const ab = to('ab', air ? .8*cl(r.brake || 0, 0, 1)-.35*cl(r.throttle || 0, 0, 1) : 0, 16); P.hip[2] -= .09*ab; P.pel[0] += 5*ab }      // in the air he pushes the nose down with his weight, or pulls it up
    // landing: hips and chest go down between knees and elbows. A bad one throws him over the bar (bad < 0, front wheel first) or back (> 0), and he wobbles until he has it again
    P.hip[1] -= .10*sk; P.hip[2] += .035*sk; P.pel[0] += 9*sk; P.sp[1][0] += 2*sk
    P.hip[2] += .12*bad; P.hip[1] += .13*max(0, -bad); P.pel[0] -= bad > 0 ? 15*bad : 4*bad; P.sp[2][0] -= 8*bad
    if (wob > .001) { const a = (r.t ?? st.t)*23-.9, x = sin(a)*wob, y = sin(a*.5+2)*wob;      // the bike shakes with 23 rad/s (ride.js), he a moment later
      P.hip[0] += .045*x; P.pel[1] -= 6*x; P.sp[2][1] += 7*x; P.sp[1][2] += 5*y; P.hip[2] += .02*y }
    // the bike moves, the body stays: turn the place of the hips round the middle of the bike against its yaw and lean
    const rk = roll*mix(.42, .60, fly), pv = V(0, .60+py, .05), hp = V(...P.hip).sub(pv).applyQuaternion(q.setFromAxisAngle(Z1, -rk*.55)).applyQuaternion(q.setFromAxisAngle(Y1, -yaw*-.42*(1-wk))).add(pv)
    P.hip = [hp.x, hp.y-.05*abs(yaw), hp.z]; P.pel[1] += rk/RAD*.45; P.pel[2] += yaw/RAD*.46*-(1-wk*.85); for (let i = 0;i < 3;i++) { P.sp[i][1] += rk/RAD*.16; P.sp[i][2] -= yaw/RAD*.13*(1-wk*.85) }
    P.hip[1] -= .022*crv; P.pel[0] += 3*crv; P.sp[2][0] += 3*crv      // low over the bar in a curve
    { const a_ = P.pel[0]+P.sp[0][0]+P.sp[1][0]+P.sp[2][0], x_ = a_-58; if (x_ > 0 && fl < .01) { const d = x_-10*Math.tanh(x_/10); P.pel[0] -= d*.6; P.sp[1][0] -= d*.2; P.sp[2][0] -= d*.2 } }      // never folded flat over the tank
    { const a = tp*(1-fl), y = P.hip[1]-.25-py, z = P.hip[2]-.11; P.hip[1] += -z*sin(a)-y*(1-cos(a)); P.hip[2] += y*sin(a)-z*(1-cos(a)); P.pel[0] -= a/RAD*.85 }
    // where stretched arms and legs have pulled the hips to: remembered with its speed, goes back softly
    const pull = ['px','pY','pz'].map(n => to(n, 0, 9)); if (first) pull.fill(0); pull.forEach((x,i) => P.hip[i] += x)
    { const d = P.hip[1]-.875-py; if (d < .10) P.hip[1] = mix(.875+py+.10*exp((d-.10)/.10), P.hip[1], fl) }      // the seat is in the way
    const cs_ = v2.copy(U.uCam.value).sub(v1.setFromMatrixPosition(group.matrix)).normalize().applyQuaternion(qi).x; v1.set(r.vx, r.vy, r.vz)      // where the camera stands, -1 left .. 1 right of him
    // elbows: more out and up when pressed, long arms when he reaches for the ground
    P.el = [P.el[0]+.22*br+.010*pit+.30*max(0, hit)+.15*prS, P.el[1]+.030*pit*(1-max(0, -bad))-.35*max(0, -bad)-.16*crv*(1-br)+.42*br+.75*max(0, sk)+.16*prS, P.el[2]+.06*crv-.10*br]
    // knees open when the legs take a blow, and close again on the tank
    P.kn = [P.kn[0]+.020*pit+.10*wx*wx+.34*max(0, hit)+.12*prS, P.kn[1], P.kn[2]]
    // leaned over, the arm on the upper side hangs down from the shoulder instead of standing out like a wing: forearm and glove stay in sight
    for (const [n,m] of [['elL',-1],['elR',1]]) { const ou = max(0, -m*ld)*(1-wk)*(1-fl), in_ = max(0, m*ld)*(1-wk)*(1-fl), up_ = max(ou, -.65*m*sld)*(1-.9*ss(.66, .92, m*cs_)), h = 1.05*Math.tanh(max(0, m*roll)*2.4)*(1-wh)*(1-fl)*(1-.75*up_), lo = m*yaw > 0 ? wk : 0      // ou: the arm on the outside of the bend, elbow up. in_: the other one bends and stays close
      P[n] = [P.el[0]*(1-.55*h)*(1-.62*lo)+.34*up_-.14*in_, P.el[1]-.95*h-.04*wk-1.1*lo+.10*up_*(1-.6*min(1, 1.4*abs(roll)))-.18*in_, P.el[2]+.10*h-.06*up_+.12*in_] }
    // a flight has phases: stretched, pulled up under him, stretched again. No two moments with the same outline
    { const u_ = cl((r.airT || 0)/max(.4, (r.airT || 0)+(r.toLand < 9 ? r.toLand : 9)), 0, 1), k_ = air && !isF ? fly*(1-rea) : 0, a_ = sin(PI*u_**.72)**2, b_ = sin(2*PI*u_**.72); P.hip[1] += (.085-.125*a_)*k_*(wh > .01 ? 1 : 0)*ss(.15, .35, u_); P.hip[2] += .05*b_*k_; P.pel[0] += 9*b_*k_; P.sp[2][0] -= 6*b_*k_; P.kn = [P.kn[0]+.35*a_*k_, P.kn[1], P.kn[2]]
      if (gp && gp.id === 'jump2') { const c_ = exp(-(((u_-.50)/.085)**2))*k_; P.hip[1] += .085*c_; P.hip[2] += .05*c_; P.pel[0] += 7*c_; P.sp[2][0] -= 9*c_ } }      // in the middle of the long flight he pushes the bike away once
    // upside down in the ring: the weight goes, he opens up, arms and legs longer, and looks up towards the way out. Pressed deep before and after
    const top = to('top', air || isF ? 0 : ss(.10, -.85, v2.set(0, 1, 0).applyQuaternion(q.set(...r.q)).y), 4.5); P.hip[1] += .135*top; P.hip[2] += .015*top; P.pel[0] += 7*top; P.sp[1][0] -= 5*top; P.sp[2][0] -= 9*top; P.kn = [P.kn[0]+.25*top, P.kn[1], P.kn[2]]
    // one foot off the peg. Flat right bend on the tree: the inner leg goes forward as a brace. Jump 1 and 3: the leg on the side of the lens hangs loose for a moment
    { const T_ = r.airT, j = gp && air ? gp.id : '', c1 = zB ? ss(.46, .60, r.lean || 0)*ss(zB.a-16, zB.a-9, s)*(1-ss(zB.a+22, zB.a+30, s)) : 0
      // a long slide in a tight bend: the inner foot comes off and goes forward, ready to catch him. Only after .3 s, never in a small step of the rear
      const tight = !air && (r.slide || 0) > 1.6 && abs(dr) > .20 && abs(r.lean || 0) > .34 && dr*(r.lean || 0) > 0 && L0*Math.sign(dr) > (live ? -.3 : .1) && v > 5; st.sl = tight ? min(.9, (st.sl || 0)+dt) : max(0, (st.sl || 0)-dt*2.5); const fs_ = ss(.28, .50, st.sl), fS = to('fS', fs_*ss(.10, .22, abs(dr))*ss(.16, .34, abs(r.lean || 0))*(1-air), 11), fs = st.sd = fS > .02 ? st.sd || Math.sign(dr) : Math.sign(dr)
      const fR = to('fR', c1, 9), lR = to('lR', j === 'jump1' ? ss(.62, .80, T_)*ss(.95, 1.20, tl) : 0, 8), lL = to('lL', j === 'jump3' ? ss(.45, .65, T_)*ss(.72, .95, tl) : 0, 8.5)
      if (fR > lR) P.foR = [fR, .215, .235, -.50, 16, -24]; else if (lR > 0) { P.foR = [lR, .24, .10+.03*wy, .40, 22, 42]; P.hip[1] += .175*lR; P.hip[2] += .075*lR; P.hip[0] -= .03*lR; P.pel[0] += 15*lR; P.sp[2][0] -= 8*lR; P.kn = [P.kn[0]+.15*lR, P.kn[1], P.kn[2]] }
      if (fS > .002 && !(fR > .01)) { P[fs > 0 ? 'foR' : 'foL'] = [fS, .200, .150, -.42, 14, -18]; P.hip[0] -= .02*fs*fS }
      const lS = (1-r.air)*(r.s < 40 ? ss(9.5, 5, r.v) : 0); if (lS > 0) { P.foL = [lS, .175, .075, .13, 16, 16]; P.hip[0] += .02*lS }
      if (lL > 0) { P.foL = [lL, .26, .10+.03*wy, .40, 24, 42]; P.hip[1] += .10*lL; P.hip[2] += .03*lL; P.hip[0] += .03*lL; P.pel[0] += 8*lL } }
    { const c_ = sp('near').x; P.hip[1] += .75*c_; P.hip[2] += .65*c_ }
    const pb = params(B, P, H)
    // shoulders never come down onto the grips, otherwise the elbows fold over: he is held off as far as needed
    { const d = min(...SD.map(s => B.at('uarm'+s).distanceTo(pb.hand[s].o))), t_ = (sp('near').x+.275-d)*(1-fl); to('near', .02*Math.log(1+exp(cl(t_/.02, -30, 30))), 45) }
    // both gloves stay in sight: where the upper arm would hide a glove from the camera, the elbow turns down and in, round the line from shoulder to hand
    { const cb = U.uCam.value.clone().sub(V().setFromMatrixPosition(group.matrix)).applyQuaternion(qi)
      SD.forEach(s => { const m = sg[s], S_ = B.at('uarm'+s), h_ = pb.hand[s].o, g_ = B.mv('hand'+s, B.tips['knu'+s]), d = h_.clone().sub(S_), L = min(d.length(), (B.L.ua+B.L.fa)*.998); d.normalize(); const x = (B.L.ua**2-B.L.fa**2+L*L)/(2*L), rr = sqrt(max(0, B.L.ua**2-x*x)), e = pb.ep[s].clone(); e.addScaledVector(d, -e.dot(d)).normalize(); const t_ = V().crossVectors(d, e), si = Math.tanh(8*(t_.x*-m-t_.y))      // not a switch: with one the elbow jumped 7 cm when it came up
       
        const w = g_.clone().sub(cb), D_ = w.length(); w.normalize(); const fl_ = p => { const a = p.clone().sub(cb), k = a.dot(w); return [a.multiplyScalar(D_/max(.2, k)).addScaledVector(w, -D_), k] }, [A,ka] = fl_(S_); let sw = 0, sf = 0
        for (let i = 0;i < 8;i++) { const f = i*.13, E = S_.clone().addScaledVector(d, x).addScaledVector(e, rr*cos(f*si)).addScaledVector(t_, rr*sin(f*si)), [C,kc] = fl_(E), ab = C.clone().sub(A), u = cl(-A.dot(ab)/max(1e-6, ab.lengthSq()), 0, 1), ds = A.clone().addScaledVector(ab, u).length(), hid = ss(-.02, .06, D_-mix(ka, kc, u)), c = (max(0, .125-ds)/.05)**2*hid+.55*f*f, q_ = exp(-c*7); sw += q_; sf += q_*f }
        const f = to('ev'+s, sf/sw, 7); pb.ep[s] = e.multiplyScalar(cos(f*si)).addScaledVector(t_, sin(f*si)) }) }
    // ---- head: looks where he is going and does not shake
    const ck = B.D[B.ix.chest], a = K.at(min(K.LEN-2, s+9+v*.50)), hd = B.at('head').clone().applyMatrix4(group.matrix), look = V(a.x+a.n[0]*1.1, a.y+a.n[1]*1.1, a.z+a.n[2]*1.1).sub(hd).normalize(), up = V(...K.at(s).n)
    if (live && !air) look.lerp(v2.copy(v1).normalize(), .6*ss(3, 8, v)).normalize()      // a player looks where he rides, not only where the road goes
    if (isF) { look.copy(v1).setY(0).normalize(); up.set(0, 1, 0) }
    const bz = look.clone().negate(), bx = V().crossVectors(up, bz).normalize(), by = V().crossVectors(bz, bx), hq = Qn().setFromRotationMatrix(m2.makeBasis(bx, by, bz))
    // follows with a delay of 1/9 s, exact for a target that turns evenly during the step
    if (hq.dot(st.hx) < 0 && !first) hq.set(-hq.x, -hq.y, -hq.z, -hq.w)
    if (first) st.hq.copy(hq); else { if (st.hq.dot(hq) < 0) st.hq.set(-st.hq.x, -st.hq.y, -st.hq.z, -st.hq.w); const e = exp(-9*dt), b = (1-e)/(9*dt), f = k => st.hq[k]*e+st.hx[k]*(b-e)+hq[k]*(1-b); st.hq.set(f('x'), f('y'), f('z'), f('w')).normalize() } st.hx.copy(hq)
    let hl = qi.clone().multiply(st.hq).multiply(eul(0, led*7, -led*40+wg*3*wv(1.9, 3.1, 5.3, 1.1)))
    // the eyes go up, not the helmet: seen from the chase camera the peak stays behind the crown. Everything above +1 degree (against the bike) is pressed down to there
    { const f = V(0, 0, -1).applyQuaternion(hl), p_ = asin(cl(f.y, -1, 1)), L_ = .02, w_ = .10, d_ = p_-(L_-w_*Math.log(1+exp(cl((L_-p_)/w_, -30, 30)))+.08*max(0, p_-L_)); const ax = V().crossVectors(f, Y1); if (ax.lengthSq() > 1e-6) hl.premultiply(q.setFromAxisAngle(ax.normalize(), -d_*(1-ss(.3, 1, fl))*(1-.85*top))) }
    { const rl = ck.clone().invert().multiply(hl), an = 2*acos(min(1, abs(rl.w))), mx = 74*RAD; if (an > mx) hl = ck.clone().slerp(hl, mx/an) }      // not further than a neck can
    if (fl > 0) hl.slerp(ck.clone().multiply(eul(-46, 0, 0)), ss(.30, 1, fl))
    if (en_ > 0) { const g_ = eul(6, 0, 0).premultiply(Qn().setFromRotationMatrix(m2.lookAt(V(), V(v1.x, -4.2, v1.z), V(0, 1, 0)))).premultiply(qi), rl = ck.clone().invert().multiply(g_), an = 2*acos(min(1, abs(rl.w))), mx = 62*RAD; hl.slerp(an > mx ? ck.clone().slerp(g_, mx/an) : g_, ss(.15, .85, en_)) }      // coming out of the flip he looks for the ground
    pb.head = hl.multiply(eul(sh*60+buzz*200+nod*.55-4*br, 0, (-7-17*(1-go))*(1-fly)+(yaw < 0 ? -42 : -24)*wk*(1-fl)*ss(.75, 1.5, tl))); done(pb, H)
    ;['px','pY','pz'].forEach((n,i) => { const o = B.off.getComponent(i), q = sp(n); q.x += o; q.v = st.set ? 0 : cl(q.v+o/max(dt, 1/960), -5, 5) })
    if (first) { st.set = 1; for (let i = 0;i < 60;i++) update(t, 1/240, r); st.set = 0 }      // let the pose settle before the first picture, otherwise he jumps into it and is smeared
  }
  return {update, demo(n) { st.demo = n }, st, S}
}
