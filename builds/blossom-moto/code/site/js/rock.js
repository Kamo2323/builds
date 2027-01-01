// ALL STONE THAT NOBODY BUILT: start hill, ridge with the cliff tip, landing pillar, pillars in the clouds, the great cliff on the right.
// The geometry is made by tools/rock/gen.cpp (stacked, jointed, broken granite blocks); this file places it and says what the surface is.
// Vertex colour aC: r = how open the place is, g = edge (0) .. crack (1), b = earth on the rock, a = number of the block.
import * as T from 'three'
import {mat,val} from './core.js'
import * as K from './track.js'
import {SK} from './sky.js'
import {REAL} from './look.js'
import {bank} from './bank.js'
import {MeshoptDecoder as MD} from 'three/addons/libs/meshopt_decoder.module.js'
export const SHOW = -99   // cliff and temple are there, solid, from the first picture on: nothing ever comes in while one looks
// geometry packed by tools/rock/make.py (meshopt compression): object of BufferGeometries by name, userData = {c middle, k size, n triangles}
const AT = {u4:Uint32Array, u2:Uint16Array, i2:Int16Array, u1:Uint8Array, i1:Int8Array}
export async function stone(path) {
  const [f] = await Promise.all([fetch(`./assets/${path}.bin`), MD.ready]); if (!f.ok) throw new Error(path+' '+f.status)
  const b = await f.arrayBuffer(), n = new DataView(b).getUint32(0, true), j = JSON.parse(new TextDecoder().decode(new Uint8Array(b, 4, n))), o = 4+n+(4-n%4)%4, out = {}
  for (const m of j.meshes) {
    const g = new T.BufferGeometry
    for (const a of m.attrs) {
      let v = new AT[a.t](a.n*a.k); const u = new Uint8Array(v.buffer), q = new Uint8Array(b, o+a.o, a.z || v.byteLength)
      if (!a.z) u.set(q); else if (a.k === 1) MD.decodeIndexBuffer(u, a.n, v.BYTES_PER_ELEMENT, q); else MD.decodeVertexBuffer(u, a.n, v.BYTES_PER_ELEMENT*a.k, q)
      if (a.name === 'index') g.setIndex(new T.BufferAttribute(v, 1)); else g.setAttribute(a.name, new T.BufferAttribute(v, a.k, a.norm))
    }
    g.boundingSphere = new T.Sphere(new T.Vector3(...m.c), m.r); g.boundingBox = new T.Box3(new T.Vector3(...m.min), new T.Vector3(...m.max)); g.userData = m.extra; out[m.name] = g
  }
  return out
}
// how the stone looks. uK.x = metres of the big pattern, y = middle, z = small; uWet = middle of the waterfall (x z) and its two radii
export const DECL = `uniform sampler2D tA,tB,tC,tG,tGn;uniform vec4 uWet;uniform float uMoss;
struct Tr{vec2 uv,dx,dy;int k;};
// one of the three sides, picked by chance: the many film steps blend them
Tr pick(vec3 p,vec3 n,float s,float r,vec3 X,vec3 Y){vec3 w=pow(abs(n),vec3(5.));w/=w.x+w.y+w.z;Tr t;vec2 f=vec2(s,-s);if(r<w.x){t.k=0;t.uv=p.zy*f;t.dx=X.zy*f;t.dy=Y.zy*f;}else if(r<w.x+w.y){t.k=1;t.uv=p.xz*f;t.dx=X.xz*f;t.dy=Y.xz*f;}else{t.k=2;t.uv=p.xy*f;t.dx=X.xy*f;t.dy=Y.xy*f;}return t;}   // pictures stand upright: their first row is at the top
void shuf(inout Tr t,vec3 p,float f,float r){float a=n3(p*f)*7.;float i=floor(a+r-.5);vec2 o=vec2(h11(i+3.1),h11(i+17.7));t.uv+=o;}   // jumps to another part of the picture from place to place, so that nothing repeats
vec4 tx(sampler2D s,Tr t){return textureGrad(s,t.uv,t.dx,t.dy);}
float ln(float v,float k){float w=max(k,fwidth(v)*1.3);return smoothstep(w,0.,abs(v-.5))*k/w;}   // thin line where a noise passes its middle = long cracks
vec3 nr(Tr t,vec4 m,float k){vec2 q=(m.xy*2.-1.)*k;return t.k==0?vec3(0.,q.y,q.x):t.k==1?vec3(q.x,0.,q.y):vec3(q.x,q.y,0.);}
`
// look b: grey stone instead of warm one, dark wet streaks, moss that is dull olive with dry brown places. Works on st (stone) and mo (moss)
const REALR = `{float y_=dot(st,vec3(.3,.55,.15));st=mix(st,vec3(y_)*mix(vec3(.96,.99,1.04),vec3(1.06,1.,.91),id),.72);
float w1=n3(P*vec3(1.1,.045,1.1)+13.)*.55+n3(P*vec3(3.7,.10,3.7)+5.)*.45,ws=smoothstep(.50,.66,w1)*smoothstep(.55,.05,up);st=mix(st,st*vec3(.34,.35,.37),ws*.8);
st*=mix(.72,1.18,smoothstep(.32,.68,n3(P*.55+3.)*.6+n3(P*2.3)*.4));
float dr_=smoothstep(.42,.60,n3(P*.45+50.)*.55+n3(P*2.6+4.)*.45),ml=dot(mo,vec3(.3,.55,.15));mo=mix(vec3(ml)*vec3(.98,1.10,.48),ml*vec3(1.75,1.22,.68),dr_*.85)*.92;}`
export const FRAG = `
vec3 X=dFdx(vP),Y=dFdy(vP);float r0=ign(gl_FragCoord.xy),r1=fract(r0*17.31+.37),r2=fract(r0*41.7+.71);float zc=distance(vP,uCam);
vec3 P=PLACE;
float open=vC.r,crk=vC.g,id=vC.a,soil=vC.b*smoothstep(.18,.62,G.y+.45*(n3(vP*1.9)-.5)+.25*(n3(vP*7.)-.5));
Tr a=pick(P,G,1./15.,r0,X,Y),b=pick(P,G,1./5.2,r1,X,Y),c=pick(P,G,1./1.15,r2,X,Y);shuf(c,P,.5,r0);     // the first two lie exactly where the maker (gen.cpp) pressed them into the shape
vec4 A=tx(tA,a),B=tx(tB,b),C=tx(tC,c);                                  // normal x y, brightness, warmth
float nk=smoothstep(45.,8.,zc);
vec3 nn=normalize(G+nr(a,A,1.)+nr(b,B,.9)+nr(c,C,.6*nk));
float la=A.b*2.,lb=B.b*2.,lc=mix(1.,C.b*2.,.35+.45*nk);
// granite: grey, a little warm, every block a little different
float big=fb3(P*.045),mid=n3(P*vec3(.35,.12,.35)+5.),up=G.y;
vec3 st=mix(vec3(.076,.074,.074),vec3(.200,.181,.160),sat(.5+1.1*(la-1.)+.8*(lb-1.)+1.1*(big-.5)));
st*=mix(vec3(.80,.85,.92),vec3(1.14,1.05,.95),id)*mix(1.,la,.5)*mix(1.,lb,.55)*lc;
st*=mix(vec3(1.),vec3(1.24,1.0,.76),sat((A.a-.5)*1.1+(B.a-.5)*1.6+.45*smoothstep(.52,.75,fb3(P*vec3(.19,.08,.19)+31.))));
// weather: dark streaks that run down, washed out edges, pale lichen
float str=smoothstep(.44,.74,n3(P*vec3(.8,.05,.8)+big*2.)*.6+n3(P*vec3(2.9,.11,2.9))*.4)*smoothstep(.45,-.1,up);
st*=1.-.62*str*(.6+.4*lb);
st*=mix(1.18,.36,smoothstep(.36,.92,crk));
vec3 Pw=P+.35*(n3(P*1.7)-.5);float cr=max(max(ln(n3(Pw*vec3(.62,.045,.62)+40.),.020),.75*ln(n3(Pw*vec3(1.7,.13,1.7)+9.),.026)),.55*ln(n3(Pw*vec3(.16,.75,.16)+71.),.022))*smoothstep(.75,.35,abs(up));   // fine joints, mostly upright
st*=1.-.72*cr;
float li=smoothstep(.58,.68,n3(P*2.3)*.55+n3(P*8.3)*.3+C.b*.15)*smoothstep(.42,.7,n3(P*.22+7.))*smoothstep(-.5,.3,up)*nk;
st=mix(st,mix(vec3(.33,.35,.28),vec3(.36,.31,.10),step(.6,n3(P*1.3+9.)))*lc,.55*li);
// moss, grass and earth on everything that looks up
Tr g=pick(P,G,1./2.1,r1,X,Y);shuf(g,P,.16,r0);vec4 M=tx(tG,g),Mn=tx(tGn,g);
float wet=smoothstep(uWet.w,uWet.z,length(vP.xz-uWet.xy)-max(0.,24.-vP.y)*.07);
float mk=up*1.1+.35*(nn.y-up)+.7*(fb3(P*.7+3.)-.5)+.5*(big-.5)+.30*(1.-open)-.18*(lb-1.)+.12*(M.a-.5)+.2*wet-1.1*max(0.,.47-crk);
float ms=smoothstep(.55,.66,mk);ms=max(ms,.8*smoothstep(.50,.60,mk+.30*smoothstep(.5,.9,crk)*step(-.35,up)));
float dry=fb3(P*.23+20.),lm=dot(M.rgb,vec3(.3,.6,.1))/.13,gr=sat((M.g-M.r)*9.+.5);
vec3 mo=mix(vec3(.070,.074,.020),vec3(.034,.062,.013),smoothstep(.34,.56,dry+.25*(gr-.5)))*mix(.7,1.25,n3(P*3.1))*lm;
mo=mix(mo,M.rgb*.75,.45)*mix(.42,1.32,smoothstep(.15,.75,M.a+.35*(n3(P*11.)-.5)));   // tufts: dark between, light on top
float ear=soil*smoothstep(.56,.72,fb3(P*.6+11.)+.18*(1.-gr));${REAL ? REALR : ''}
vec3 ea=mix(vec3(.060,.043,.030),vec3(.15,.112,.078),sat(lm*.5))*mix(.8,1.1,n3(P*7.));
ms=max(ms,soil*.96);
vec3 mN=normalize(G+nr(g,Mn,1.1)+.25*(nn-G));
alb=mix(st,mix(mo,ea,ear),ms);N=normalize(mix(nn,mN,ms));ro=mix(.86-.12*(lb-1.),.95,ms);ao=mix(.55+.45*sat(la*.5+lb*.5-.1),.5+.5*M.a,ms)*(.35+.65*open);
alb*=mix(1.,.5,wet);ro=mix(ro,.36,wet*(1.-.6*ms));tr=mo*ms*.22*(1.-ear);
`
// the great walls (cliff, cliffn, falls): their shape has all columns, cracks and ledges already, the surface adds grain, stains and water
const WALL = `
#define F3(p) textureLod(tN3,(p)*.25,0.).a
vec3 X=dFdx(vP),Y=dFdy(vP);float r0=ign(gl_FragCoord.xy),r1=fract(r0*17.31+.37),r2=fract(r0*41.7+.71);float zc=distance(vP,uCam);
{float k_=uFade*smoothstep(uFy.x,uFy.y,vP.y+6.*(n3(vP*.07)-.5));if(k_<1.&&fract(ign(gl_FragCoord.xy)*7.77+.31)>k_)AWAY;}   // the foot melts into the clouds
vec3 P=vP;float cm=(1.-uBare)*smoothstep(-285.,-315.,P.z)*smoothstep(-.1,.25,dot(G,uSun));X*=1.+.6*cm;Y*=1.+.6*cm;float open=vC.r,crk=vC.g,id=vC.a,up=G.y,big=F3(P*.030+2.),mid=F3(P*vec3(.13,.05,.13)+7.);
Tr a=pick(P,G,1./10.5,r0,X,Y),b=pick(P,G,1./3.7,r1,X,Y),c=pick(P,G,1./1.15,r2,X,Y);shuf(a,P,.055,r1);shuf(b,P+31.,.16,r2);shuf(c,P,.5,r0);
vec4 A=tx(tD,a),B=tx(tD,b),C=tx(tC,c);float nk=smoothstep(45.,8.,zc),nb=smoothstep(130.,30.,zc);
vec3 nn=normalize(G+nr(a,A,1.15-.25*cm)+nr(b,B,(.8-.30*cm)*nb)+nr(c,C,(.6-.25*cm)*nk));
float la=A.b*2.,lb=mix(1.,B.b*2.,.75*nb),lc=mix(1.,C.b*2.,.35+.45*nk);
float tone=sat(.42+.75*(la-1.)+.50*(lb-1.)+1.5*(big-.5)+.55*(id-.5)+.7*(mid-.5));
vec3 st=mix(vec3(.094,.083,.079),vec3(.292,.240,.194),tone)*lc;
st*=mix(vec3(1.),vec3(1.24,.93,.66),sat((A.a-.5)*1.8+.65*smoothstep(.50,.72,F3(P*vec3(.11,.05,.11)+31.))));   // rust where water came out of the cracks
float wet=smoothstep(uWet.w,uWet.z,length(vP.xz-uWet.xy)-max(0.,uWet2-vP.y)*.10+3.*(mid-.5));
float str=smoothstep(.50,.74,n3(P*vec3(.55,.045,.55)+big*3.)*.55+n3(P*vec3(1.9,.13,1.9))*.45)*smoothstep(.5,.0,up);
st*=1.-mix(.34,.58,max(uBare,smoothstep(50.,120.,zc)))*str*(.55+.45*smoothstep(.45,.8,crk)+.5*wet);                                                             // dark water stains
st*=mix(1.10,.23,smoothstep(.46,.84,crk));st*=mix(1.,.45,smoothstep(.95,.35,la)*mix(.5,.8,max(uBare,smoothstep(50.,120.,zc))));
float nj=smoothstep(135.,45.,zc)*(1.-uBare);if(nj>0.){vec3 Pw=P+1.1*(textureLod(tN3,P*.21,0.).agb-.5);   // near: joints, bedding and plates between them, so that no wall is a smooth lump. Every plate has its own tone and looks a little another way
 float n1=n3(Pw*vec3(.55,.050,.55)+40.),n2_=n3(Pw*vec3(.13,.62,.13)+71.),n3_=n3(Pw*vec3(1.5,.22,1.5)+9.),pl_=fract((floor(n1*4.)*.37+floor(n2_*4.)*.61)*3.7);float n4_=n3(Pw*vec3(.055,.21,.055)+23.),j=max(max(ln(n1,.030),.95*ln(n2_,.030)),max(.7*smoothstep(80.,38.,zc)*ln(n3_,.030),ln(n4_,.016)))*smoothstep(.8,.4,abs(up))*nj;pl_=fract(pl_+floor(n4_*4.)*.43);
 st*=mix(1.,mix(.54,1.24,pl_),nj);st*=1.-.84*j;nn=normalize(nn+nj*vec3(.42*(pl_-.5),.30*(fract(pl_*3.1)-.62),.42*(fract(pl_*5.3)-.5)));}
float li=smoothstep(.56,.70,n3(P*1.9)*.5+n3(P*6.3)*.3+C.b*.2)*smoothstep(.45,.7,n3(P*.17+7.));st=mix(st,vec3(.30,.31,.26)*lc,.30*li);
Tr g=pick(P,G,1./2.1,r1,X,Y);shuf(g,P,.16,r0);vec4 M=tx(tG,g),Mn=tx(tGn,g);
float rim=uBare*smoothstep(-205.,-212.,vP.z);float bare=uBare*(1.-.7*rim)*smoothstep(.47,.60,F3(P*.42+17.)+.25*(mid-.5));                                                       // on the ridge the stone comes through the turf
float mk=up*1.15+.30*(nn.y-up)+.6*(F3(P*.55+3.)-.5)+.45*(big-.5)+.25*(1.-open)+.12*(M.a-.5)+.16*wet+.16*rim*up-1.1*max(0.,.47-crk)-.75*bare+nj*.42*smoothstep(.50,.62,F3(P*vec3(.42,.055,.42)+19.))*smoothstep(-.3,.15,up);
float ms=max(smoothstep(.56,.70,mk),.75*smoothstep(.50,.62,mk+.34*smoothstep(.5,.9,crk)*step(-.35,up)));
float dry=F3(P*.23+20.),lm=dot(M.rgb,vec3(.3,.6,.1))/.13,gr=sat((M.g-M.r)*9.+.5);
vec3 mo=mix(vec3(.066,.072,.020),vec3(.030,.056,.013),smoothstep(.34,.56,dry+.25*(gr-.5)))*mix(.7,1.25,n3(P*3.1))*lm;
mo=mix(mo,M.rgb*.75,.40)*mix(.42,1.25,smoothstep(.15,.75,M.a+.35*(n3(P*11.)-.5)));ms=max(ms,vC.b*smoothstep(.18,.62,up+.45*(n3(vP*1.9)-.5))*.96*(1.-.9*smoothstep(.3,.8,bare+.5*(M.a-.5))));
float ear=vC.b*(1.-.8*rim)*smoothstep(.54,.72,F3(P*.6+11.)+.18*(1.-gr));   // the landing pillar is a mossy rock up to its edge
${REAL ? REALR : ''}mo=mix(mo,mix(vec3(.060,.043,.030),vec3(.15,.112,.078),sat(lm*.5))*mix(.8,1.1,n3(P*7.)),ear);
vec3 mN=normalize(G+nr(g,Mn,1.1)+.25*(nn-G));
alb=mix(st,mo,ms);N=normalize(mix(nn,mN,ms));ro=mix(.88-.12*(lb-1.),.95,ms);ao=mix(.6+.4*sat(la*.5+lb*.5-.1),.5+.5*M.a,ms)*(.22+.78*open);
alb*=mix(vec3(1.),vec3(.40,.44,.50),wet*(1.-.5*ms));ro=mix(ro,.34,wet*(1.-.6*ms));tr=mo*ms*.22*(1.-ear);
{float k=(1.-uBare)*ms*smoothstep(.62,.25,up);alb*=mix(vec3(1.),vec3(.66,.74,.90),k);tr*=1.-.7*k;}   // moss on upright faces stays olive in the low sun, not lemon
`
// THE SEA OF CLOUDS STANDS HIGH ROUND THE TEMPLE: the map of sky.js that says how far the clouds climb (r, metres / 40) and where they have to stay below the ride (g, (height over CLOUD_Y + 20) / 80) gets higher numbers here.
// Seen from the jump past the waterfall the roofs are islands in the clouds. The clouds stay where they are, he flies over them. [x, z, reach m, height of their tops (world y), stretch along the road]
export const SWELL = [[62,-318,22,-56,1.3],[86,-326,26,-56,1],[84,-372,30,-54,1.6],[100,-440,34,-56,1.6],[114,-486,30,-58,1.4],[140,-420,44,-50,1.5]]
export const WEST = 46   // the sea west of the way, round the pillars of picture 04, stands that many metres higher: only their heads look out like islands (raw/rock/isles.mjs places them)
export const HEAPS = [17, 6]   // round heaps in that sea, 34 and 15 m wide: metres from their heads down to the folds between them
const dip = (x, z, c) => { let m = 9; const X = Math.floor(x/c), Z = Math.floor(z/c); for (let i = -1;i < 2;i++) for (let j = -1;j < 2;j++) { const a = Math.sin((X+i)*127.1+(Z+j)*311.7)*43758.5453, b = Math.sin((X+i)*269.5+(Z+j)*183.3)*43758.5453; m = Math.min(m, Math.hypot(X+i+.15+.7*(a-Math.floor(a))-x/c, Z+j+.15+.7*(b-Math.floor(b))-z/c)) } return Math.min(1, m*m*1.35) }   // 0 on the head of a heap, 1 in the fold
export function swell() {
  const t = SK.tRm?.value, im = t?.image; if (!im?.data || im.data.length !== im.width*im.height*2) { console.warn('no cloud map to raise'); return }
  const {width:W, height:H} = im, d = im.data, o = new Uint16Array(W*H*2), h = T.DataUtils.toHalfFloat, way = []; for (let s = 290;s < 640;s += 4) { const q = K.at(s); way.push([q.x, q.z, q.y]) }
  const hd = 14*Math.PI/180, sh = Math.sin(hd), ch = Math.cos(hd)                         // the road past the temple looks 14 degrees to the right
  for (let j = 0;j < H;j++) for (let i = 0;i < W;i++) {
    const x = -300+(i+.5)/W*720, z = -960+(j+.5)/H*1040, k = (j*W+i)*2; let a = d[k]/255, b = d[k+1]/255, up = 0
    for (const [cx,cz,r,y,l] of SWELL) { const u = ((x-cx)*sh-(z-cz)*ch)/l, v = (x-cx)*ch+(z-cz)*sh, q = Math.max(0, Math.hypot(u, v)-r*.45)/r; up = Math.max(up, (y-K.CLOUD_Y+74)*Math.exp(-q*q*.8)) }   // without help the tops lie 52 m under CLOUD_Y here
    up = Math.max(up, (WEST-dip(x, z, 34)*HEAPS[0]-dip(x+71, z+19, 15)*HEAPS[1])*K.sm(-300, -150, x)*(1-K.sm(-80, 30, x-Math.min(0, z+320)*.42))*K.sm(-940, -780, z)*(1-K.sm(-240, -110, z)))
    if (up > 1) { let c = 1e3; for (const [px,pz,py] of way) { const q = Math.hypot(x-px, z-pz); if (q < 70) c = Math.min(c, py-K.CLOUD_Y-9+Math.max(0, q-9)*.55) } const w = K.sm(2, 30, up); a = Math.max(a, up/40); b += ((Math.min(c, 75)+20)/80-b)*w }
    o[k] = h(a); o[k+1] = h(b)
  }
  const n = new T.DataTexture(o, W, H, T.RGFormat, T.HalfFloatType); n.minFilter = n.magFilter = T.LinearFilter; n.unpackAlignment = 1; n.needsUpdate = true; SK.tRm.value = n
}
export async function build(ctx) {
  swell()
  const [A,B,C_,G_,Gn,D_] = await ctx.texs('rock/a_n','rock/b_n','rock/c_n','rock/g_c','rock/g_n','rock/d_n')
  const F = K.FALLS, uWet = val(new T.Vector4(F.at[0], F.at[1], F.w*.5+1, F.w*.5+15))
  const uni = {tA:val(A), tB:val(B), tC:val(C_), tG:val(G_), tGn:val(Gn), uWet, uMoss:val(0)}
  const base = {decl:DECL, color:true, uni}, frag = p => FRAG.replace('PLACE', p), wall = {decl:DECL+'uniform sampler2D tD;uniform float uWet2,uFade,uBare;uniform vec2 uFy;\n#define AWAY discard\n', color:true, frag:WALL}, wu = {...uni, tD:val(D_), uWet2:val(F.lip), uFade:val(1), uBare:val(0), uFy:val(new T.Vector2(-88, -64))}
  const mR = mat({...base, name:'rock', frag:frag('vP')})
  const mC = mat({...wall, uni:wu, name:'cliff', shroud:[150, 215]}), mF = mat({...wall, uni:{...wu, uFade:val(0)}, name:'cliff'})   // mF = the buttress of the waterfall: never behind the veil (uVeil, core.js)
  const mW = mat({...wall, uni:{...wu, uWet:val(new T.Vector4(0, 9999, 1, 2)), uBare:val(1)}, name:'rock'})                                                                    // ridge and landing pillar
  const mP = mat({...wall, frag:WALL+`{float d_=distance(vP,uCam),q=smoothstep(-152.,-104.,vP.y-44.*smoothstep(400.,270.,d_)-16.*smoothstep(225.,255.,d_)*smoothstep(360.,300.,d_)+(n3(vP*.09)-.5)*26.);alb*=mix(.10,1.,q);ro=mix(1.,ro,q);N=normalize(mix(normalize(uCam-vP),N,mix(.15,1.,q)));}`, uni:{...wu, uWet:val(new T.Vector4(0, 9999, 1, 2)), uFy:val(new T.Vector2(-400, -390))}, name:'pillars', shroud:[3000, 3500]})   // whole down to the sea of clouds: no grain at the feet
  const mP2 = mat({...wall, uni:{...wu, uWet:val(new T.Vector4(0, 9999, 1, 2)), uFy:val(new T.Vector2(-400, -390))}, name:'pillars', shroud:[3000, 3500]})   // the ones that carry the temple stay whole
  const g = new T.Group, tiles = []
  const load = async (n,m,casc,o={}) => {
    let b; try { b = await stone('rock/'+n) } catch (e) { console.warn('no rock/'+n); return }
    for (const k in b) {
      const q = b[k], e = q.userData, lv = [q.index]; for (let i = 1;q.attributes['i'+i];i++) { lv.push(q.attributes['i'+i]); q.deleteAttribute('i'+i) }
      const x = new T.Mesh(q, m); x.position.set(...e.c); x.scale.setScalar(e.k); x.userData.casc = casc; g.add(x)
      const c = new T.Vector3(...e.c), G = lv.map(i => { const h = new T.BufferGeometry; h.index = new T.BufferAttribute(i.array, 1); for (const a in q.attributes) h.setAttribute(a, q.attributes[a]); h.boundingSphere = q.boundingSphere; h.boundingBox = q.boundingBox; return h })
      tiles.push({x, G, c, r:e.k*q.boundingSphere.radius, a:o.a ?? -1e9, b:o.b ?? 1e9, d:o.d || [56, 160]})
    }
  }
  await Promise.all([load('hill', mR, 7, {b:140}), load('ridge', mW, 7, {b:250}), load('main', mW, 7, {b:330}), load('cliff', mC, 6, {a:SHOW}), load('cliffn', mC, 7, {a:SHOW, b:620}), load('falls', mF, 7, {b:520, d:[70, 170]})])
  // pillars that stand in the sea of clouds: [variant, x, z, top y, size, turn]. round 4: p4 broad with a ledge, p5 split pair, p6 leaning needle, p7 low stump, placed by raw/rock/isles4.mjs
  const PL = (await (await fetch('./assets/rock/pillars.json')).json()).pillars
  const pil = [], low = [], one = new T.Matrix4                                              // each pillar is its own object, so that only those in the picture are drawn, with detail by distance
  await Promise.all([0,1,2,3,4,5,6,7].filter(v => PL.some(p => p[0] === v)).map(async v => {
    let b; try { b = await stone('rock/p'+v) } catch { return }
    for (const k in b) { const q = b[k], e = q.userData, lv = [q.index]; for (let i = 1;q.attributes['i'+i];i++) { lv.push(q.attributes['i'+i]); q.deleteAttribute('i'+i) } const D = new T.Matrix4().makeTranslation(...e.c).scale(new T.Vector3(e.k, e.k, e.k))
      const aI = new T.InstancedBufferAttribute(new Float32Array([.5, 0, 0, 0]), 4), G = lv.map(i => { const h = new T.InstancedBufferGeometry; h.index = new T.BufferAttribute(i.array, 1); for (const a in q.attributes) h.setAttribute(a, q.attributes[a]); h.setAttribute('aI', aI); h.instanceCount = 1; h.boundingSphere = q.boundingSphere; h.boundingBox = q.boundingBox; return h })
      PL.filter(p => p[0] === v).forEach(p => { const x = new T.InstancedMesh(G[0], p[1] > 0 ? mP2 : mP, 1); x.setMatrixAt(0, one.makeRotationY(p[5]).scale(new T.Vector3(p[4], p[4], p[4])).setPosition(p[1], p[3], p[2]).multiply(D)); x.boundingSphere = q.boundingSphere.clone().applyMatrix4(one); x.userData.casc = 4; g.add(x); pil.push({x, G, tower:p === PL[15], west:p[1] < -70 && p[2] < -230, c:x.boundingSphere.center, r:Math.min(20, x.boundingSphere.radius*.4)})
        // a second, wider copy stands under it, turned: so the foot goes down into the sea of clouds wherever the lens looks over it
        if (p[1] > 0 && p[2] < -300) return; const bb = q.boundingBox.clone().applyMatrix4(one), H = bb.max.y-bb.min.y, f = 1.32, ln = v === 6 ? .17*.6*H*.96 : 0, y = new T.InstancedMesh(G[Math.min(1, G.length-1)], x.material, 1); y.setMatrixAt(0, one.makeRotationY(p[5]+(ln ? 0 : 2.2)).scale(new T.Vector3(p[4]*f, p[4]*f, p[4]*f)).setPosition(p[1]+Math.cos(p[5])*ln, bb.min.y+H*.40-(bb.max.y-p[3])*f, p[2]-Math.sin(p[5])*ln).multiply(D)); y.boundingSphere = q.boundingSphere.clone().applyMatrix4(one); y.userData.casc = 4; g.add(y); low.push({x:y, west:p[1] < -70 && p[2] < -230}) }) }
  }))
  const v = new T.Vector3, fx = new T.Group, cl = await bank(ctx).catch(e => console.warn('no bank of clouds', e)); if (cl) fx.add(cl.mesh)
  return {group:g, fx, bank:cl, tiles, pil, PL, update(t,dt,r) {
    cl?.update(r)
    const cam = ctx.cam.position
    for (const q of tiles) { const d = Math.max(0, v.copy(q.c).sub(cam).length()-q.r), l = d < q.d[0] ? 0 : d < q.d[1] ? 1 : 2; q.x.visible = r.s >= q.a && r.s <= q.b; q.x.geometry = q.G[Math.min(l, q.G.length-1)] }
    for (const q of low) q.x.visible = !(q.west && r.s > 333)
    for (const q of pil) { q.x.visible = !(q.west && r.s > 333) && !(q.tower && r.s > 271 && r.s < 408); const d = Math.hypot(q.c.x-cam.x, q.c.z-cam.z)-q.r; q.x.geometry = q.G[Math.min(d < 105 ? 0 : d < 330 ? 1 : 2, q.G.length-1)] }
    const k = K.sm(44, 60, r.s); mC.uniforms.uShr.value.set(2000, 2400); mF.uniforms.uShr.value.set(2000, 2400); mF.uniforms.uFade.value = 1; ctx.U.uVeil.value = 0; ctx.U.uFar.value = K.sm(314, 332, r.s)   // the buttress comes behind the gates of the dive, the towers on the left go when they are outside the picture
  }}
}
