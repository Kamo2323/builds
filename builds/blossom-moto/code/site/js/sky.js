// THE SKY: colour of the evening, sun, high clouds in three layers, the sea of clouds below, haze between things, thin mist near us. Owner: sky.
// makeSky(P) returns {size(w,h,P), env(P), render(P,src,dst)}. render takes the lit picture (alpha 0 = nothing there) and writes the picture with air, clouds and sky into dst.
// High clouds: real cloud bodies, marched once with light inside into a picture of the whole upper half of the sky (tHi). Only shares are kept there (sun, shade, thickness), the colours come later, so the evening can change.
// Sea of clouds: a block of cloud (4 km square, 160 m high) is made once: how deep a point lies inside the cloud, how much sun gets there, how much sky. Every pixel walks through that block, 3D noise frays the edges near us.
import * as T from 'three'
import {fmat,GB,val,U} from './core.js'
import * as K from './track.js'
import {NAT,REAL} from './look.js'
const {CLOUD_Y} = K, f1 = x => Number(x).toFixed(5), v3 = (...a) => val(new T.Vector3(...a)), v4 = (...a) => val(new T.Vector4(...a))
const FILM = typeof location !== 'undefined' && /[?&]man/.test(location.search) && !/skylive/.test(location.search)   // ?skylive = the lighter numbers of the live game, for tests
const dir = (az,el) => { const a = az*Math.PI/180, e = el*Math.PI/180; return new T.Vector3(Math.sin(a)*Math.cos(e), Math.sin(e), -Math.cos(a)*Math.cos(e)) }
// numbers to play with (uniforms, so they can be changed while it runs: G.P.sky.k.uCl.value...)
export const SK = {
  uCl:v4(.055, 11, 24, 1.35),             // sea: thickness per metre, softness of the edge on heaps and in flat fog (m), strength of the fine edges
  uFa:v4(900, 2600, .5, 16), uFl:v4(0, .18, .5, 16), uCp:v4(1, 1, 75, FILM ? 11 : 0),            // sea far away: from, to (m from the middle of the ride), how flat, how much lower (m)
  uCs:v4(1, 1, .5, .9),                // sea: sun, sky, glow against the sun, light that wanders on inside
  uNr:v4(7, .28, 1.35, 1700),             // sea close to us (up to w metres): times thicker, times softer, times more frayed
  uNe:v4(.15, 1.5, 0, 0),                     // heads close to us (under 250 m, gone at 800): width of their soft edge (1 = 15 m), how much small form
  uLi:val(40),                       // sea: how strongly the heads close to us are modelled by light
  uNq:v4(1.3, .6, .4, .34),                // sea: how frayed the flat fog is near and far, how much calmer the last light is
  uGhz:val(new T.Vector3(1.03, .74, .87)), uCg:v4(1/230, 62, 16, 1),   // heads of the sea where it is held below the road: size (1/m), height (m), how much lower (m), on
  uFg:v4(1.2, 6, 1, 1.3),      // the last light: more haze, how narrow its gold is (26 = only at the sun), how much of the cool far air goes, brightness away from the sun
  uHz:v4(.000115, 260, .8, .00002),      // haze: per metre at cloud height, height scale m, brightness, thin mist near us per metre
  uSky:v4(1, .2, .5, .8),              // high clouds, sun disc, glow round the sun; last: own small shadows of the sea
  uPa:v4(.3, .45, .61, .4),           // sea: light left in the shadow of the high clouds, where shadow begins and ends (noise), road of light towards the sun
  uSh:val(.85),                        // sea: how far the brightest tops are held back, so that they keep their shape
  uRa:v4(.14, .05, .16, .62),          // rays of the sun through the gaps of the clouds: how strong, where they begin and end (radians from the sun)
  uVm:v4(-.05, 1, .95, .42), uFk:v4(1060, .9, .12, .75),   // mist in the valleys: where it begins, how soft, how dense, sun on it. Cloud at the flank of the volcano: height of its floor, how dense, where it begins, how soft
  uGold:val(0),                        // 1 the last light: everything low down is gold (09, 10)
  uMood:val(0),                        // 0 clear blue evening with gold low down (01, 08), 1 rose evening (05)
  uLow:val(0),                         // the same for the lowest 15 degrees over the horizon: goes to rose once and stays
  uL1:v4(), uL2:v4(), uL3:v4(), uL4:v4(),   // colours of the sea of clouds now (seaC, set in every picture): sun, sun towards the light, sky from above, sky in the hollows. bank.js uses them too
  uGl:v4(.11, .29, 15, .9),              // glow of the sky round the sun: wide (18 degrees), middle (6 to 8), small; last: how deep the orange of the sky beside it is
  uRd2:v4(2.4, 1.7, .5, 1.5),              // the same: how much brighter lit cloud gets in it, how much lighter its hollows, narrow strip close to the horizon, how bright on the mist between the hills
  uCm:v4(.5, .25, .36, .62),             // calm sea: share of the blurred cloud from 150 m on, more from 600 m on, sheets of soft fog in the hollows: how dense, how much at most
  uCf:v4(-36, 14, 30, 1),               // these sheets: height over the sea (m), how fast they thin out upwards (m), how uneven (m), light
  uLate:val(0),                        // 1 = the very last light (s 785 to 815): clouds rose gold and violet, the blue warmer
  uGs:v4(34, .5, 10, 1.6),               // glow close to the sun: how narrow (1/radians), strength and narrowness of the wide part
  uNh:v4(.84, .74, .80, .4),           // colour of the air in front of the near hills in the last light, last: how much
  uRoad:v4(1, 9.5, 12, .5),            // road of light on the sea below the sun: how strong, half width at the horizon and near us (degrees), how much cloud shadow breaks it. Gone 9 degrees under the horizon
  uAt:val(new T.Vector2(0, 0)),        // moves the whole sea of clouds, metres
  uBand:val(1),                        // mist in the valleys and cloud across the flank of the volcano (drawn here since 1 Jan 05:50, before in far.js)
  uLs:val(NAT ? dir(K.SUN_AZ-5, 13) : dir(-50, 15)),               // the sun as the clouds see it: more from the side and higher than the real one, so that lit faces turn to us
  tF:val(null), tV:val(null), tRm:val(null), tHi:val(null), tSk:val(null)
}
// ---- the colour of the sky without sun disc, d = direction. Used for the sky itself, the haze and the light map
const ART = `uniform vec4 uGl;
vec3 skyMix(float e,vec3 a,vec3 b,vec3 c,vec3 t,vec3 z){vec3 o=mix(a,b,smoothstep(-.02,.085,e));o=mix(o,c,smoothstep(.03,.25,e));o=mix(o,t,smoothstep(.13,.48,e));return mix(o,z,smoothstep(.36,1.25,e));}
${NAT ? `// natural: the sun whitens the sky around it (cream, pale yellow), away from it blue grey. A trace of rose only low at the far horizon
vec3 natSky(vec3 d){float e=max(asin(clamp(d.y,-1.,1.)),0.),mu=max(dot(d,uSun),0.),c=clamp(dot(normalize(d.xz+1e-5),normalize(uSun.xz))*.5+.5,0.,1.),w=pow(c,11.),w2=pow(c,9.);
 vec3 o=skyMix(e,mix(${REAL ? "vec3(.52,.57,.62)" : "vec3(.56,.54,.56)"},vec3(1.62,1.06,.58),w),mix(vec3(.44,.54,.68),vec3(1.45,1.02,.68),w),${REAL ? 'mix(vec3(.25,.46,.80),vec3(.78,.76,.74),w2),mix(vec3(.115,.285,.64),vec3(.26,.41,.66),w2),vec3(.045,.13,.36)' : 'mix(vec3(.19,.35,.62),vec3(.74,.70,.66),w2),mix(vec3(.085,.205,.47),vec3(.22,.34,.54),w2),vec3(.035,.10,.28)'});
 return o+vec3(1.15,.90,.58)*(.24*pow(mu,18.)+.6*pow(mu,110.));}
` : ''}vec3 skyArt(vec3 d,float Lo,float Mo,float Gd){${NAT ? 'return natSky(d);' : ''}float e=max(asin(clamp(d.y,-1.,1.)),0.),M=mix(Lo,Mo,smoothstep(.17,.44,e)),mu=max(dot(d,uSun),0.);vec2 a=normalize(d.xz+1e-5),s=normalize(uSun.xz);float c=clamp(dot(a,s)*.5+.5,0.,1.),w=pow(c,22.),w2=pow(c,3.5),wr=pow(c,6.);
 vec3 R=skyMix(e,mix(vec3(.66,.50,.55),mix(vec3(1.25,.62,.42),vec3(1.95,.80,.23),w),wr),mix(vec3(.50,.45,.57),mix(vec3(1.02,.58,.46),vec3(1.70,.78,.30),w),wr),mix(vec3(.33,.36,.53),vec3(.60,.45,.50),wr),mix(vec3(.225,.29,.50),vec3(.33,.35,.52),wr),vec3(.12,.19,.41));w2=pow(c,13.);
 vec3 B=skyMix(e,mix(vec3(.62,.60,.72),mix(vec3(1.08,.74,.58),vec3(1.95,.98,.30),w),w2),mix(vec3(.42,.57,.85),mix(vec3(.82,.72,.72),vec3(1.55,.92,.46),w),w2),mix(vec3(.25,.43,.78),vec3(.36,.52,.82),w2),vec3(.19,.34,.66),vec3(.085,.19,.46));
 w2=pow(c,3.);vec3 A=skyMix(e,mix(vec3(.86,.56,.47),mix(vec3(1.35,.68,.33),vec3(2.1,.90,.17),w),w2),mix(vec3(.66,.50,.50),mix(vec3(1.18,.66,.40),vec3(1.85,.88,.24),w),w2),mix(vec3(.36,.36,.44),vec3(.58,.47,.455),w2),mix(vec3(.20,.24,.45),vec3(.25,.29,.46),w2),vec3(.10,.17,.40));
 vec3 o=mix(mix(B,R,M),A,Gd);float y=dot(o,vec3(.3,.6,.1));o=mix(o,vec3(y)*vec3(1.35,.93,.62),(1.-uGl.w)*pow(mu,6.));o+=vec3(1.1,.46,.14)*uGl.x*pow(mu,18.)+vec3(1.15,.60,.25)*uGl.y*mix(.4,1.,Lo)*pow(mu,110.);return o*(1.-.28*(1.-Lo)*pow(mu,60.));}   // in the first seconds the sky beside the sun is held back, so that the disc stands out
`
const SKYV = `vec3 drf(vec3 d){float a=.05*sin(uT*.02),c=cos(a),s=sin(a);return vec3(d.x*c-d.z*s,d.y,d.x*s+d.z*c);}
uniform sampler2D tSk;vec2 skUV(vec3 d){float e=asin(clamp(d.y,-1.,1.))/1.5707963;return vec2(atan(d.z,d.x)*.15915494+.5,.5+.5*sign(e)*sqrt(abs(e)));}
vec3 skyL(vec3 d){return textureLod(tSk,skUV(d),0.).rgb;}
vec2 hemE(vec3 d){d.y=max(d.y,0.);vec2 p=d.xz/(abs(d.x)+d.y+abs(d.z));return vec2(p.x+p.y,p.x-p.y)*.5+.5;}
vec3 hemD(vec2 e){vec2 t=e*2.-1.,p=vec2(t.x+t.y,t.x-t.y)*.5;return normalize(vec3(p.x,max(1.-abs(p.x)-abs(p.y),0.),p.y));}
`
// ---- density of the sea of clouds
const VT = 4096, VB = -96, VY = 160
export const CLOUDS = `
uniform sampler2D tF,tRm;uniform sampler3D tV;uniform vec3 uGhz;uniform vec4 uFg,uCg,uCl,uCs,uHz,uSky,uNr,uPa;uniform float uSh;uniform vec3 uLs;uniform vec2 uAt;uniform float uMood,uGold,uLow;uniform vec4 uRoad,uRd2,uNq,uCm,uCf;uniform float uLi;uniform vec4 uNe;
const float CB=${f1(CLOUD_Y-94)},CT=${f1(CLOUD_Y+70)},CY=${f1(CLOUD_Y)};
vec2 wind(){return vec2(1.7,.9)*sin(uT*.0077)*130.;}   // drifts 1.9 m/s and turns round after 250 m: everything he can reach has been looked at
vec2 rise(vec2 p){vec2 u=(p-vec2(-300.,-960.))/vec2(720.,1040.);return textureLod(tRm,u,0.).rg*vec2(40.,80.)-vec2(0.,20.);}                       // clouds climb up at rock walls
const vec2 OB=vec2(.37,.61);const float SB=1.5698,YB=-62.;uniform vec4 uFa,uCp,uFl;float gQ=1.;   // gQ: how flat the sea is pressed here (far from the ride it is calm and low, so that the hills stand free)
// x height of the top, y how far the block is moved up here, z which of the two sizes of the block, w heaped (1) or flat fog (0)
vec4 fld(vec2 p,float lod){vec2 q=p+wind()+uAt;vec4 a=textureLod(tF,q/${VT}.,lod),b=textureLod(tF,q/6430.+OB,max(lod-.6,0.));float k=smoothstep(.43,.52,textureLod(tN3,vec3(q/9300.,.37),0.).a),m=(textureLod(tN3,vec3(q/15000.+.4,.83),0.).a-.47)*70.;
 vec2 rc=rise(p);float tp=mix(a.x,(b.x+20.)*SB-20.,k),sh=m+rc.x,ov=max(0.,tp+sh-rc.y+8.);sh-=ov*ov/(ov+8.)*uCp.x;float fr=smoothstep(uFa.x,uFa.y,length(p-vec2(40.,-480.)));gQ=mix(1.,uFa.z,fr);{float fl=mix(mix(uFl.x,uFl.y,uMood),uFl.z,uGold);gQ*=1.-fl;sh+=fl*uFl.w-uFa.w*fr;}return vec4((tp-YB)*gQ+YB+sh,sh,k,mix(a.y,b.y,k));}
// x metres inside the cloud, y share of the sun (as exp(-.3 depth)), z share of the sky, w heaped
vec4 vol(vec3 p,vec4 F,float lod){vec2 q=p.xz+wind()+uAt;float y=(p.y-CY-F.y-YB)/gQ+YB,h=(y-(${VB}.))/${VY}.;vec4 a=vec4(0.);if(F.z<.999){a=textureLod(tV,vec3(q/${VT}.,h),lod);a.x=(a.x-.5)*96.-max(h-1.,0.)*160.;}
 if(F.z>.001){float hb=((y+20.)/SB-20.-(${VB}.))/${VY}.;vec4 b=textureLod(tV,vec3(q/6430.+OB,hb),max(lod-.6,0.));b.x=(b.x-.5)*96.*SB-max(hb-1.,0.)*200.;a=F.z<.999?mix(a,b,F.z):b;}a.x*=gQ;return a;}
float sunRoad(vec3 d){vec2 s=normalize(uSun.xz),h=normalize(d.xz+1e-6);float c=dot(h,s);if(c<.8)return 0.;float a=asin(clamp(h.x*s.y-h.y*s.x,-1.,1.))*57.2958/mix(uRoad.y,uRoad.z,smoothstep(0.,.16,-d.y));return exp(-a*a)*smoothstep(-.156,-.045,d.y);}   // the road of light below the sun, 1 in its middle
float sunny(vec2 p){vec2 s=normalize(uSun.xz),q=vec2(dot(p,vec2(-s.y,s.x)),dot(p,s))+uT*vec2(2.,3.);float n=textureLod(tN3,vec3(q/vec2(4200.,9500.),.19),0.).a*.68+textureLod(tN3,vec3(q/vec2(1500.,3100.),.57),0.).a*.32;return mix(uPa.x,1.,smoothstep(uPa.y,uPa.z,n));}
float fray(vec3 p,float t){vec3 w=p+vec3(uT*2.1,-uT*.5,uT*1.2);vec4 a=textureLod(tN3,w/190.,0.);float o=(a.g-.47)*34.+(a.b-.47)*20.;if(t<900.){float f=smoothstep(900.,300.,t);o+=((textureLod(tN3,w.yzx/53.,0.).g-.47)*15.+(textureLod(tN3,w.zxy/19.,0.).g-.47)*3.6)*f;if(uCp.w>0.&&t<620.){o+=(textureLod(tN3,w.yxz/7.1,0.).g-.47)*uCp.w*.5*smoothstep(620.,200.,t);if(t<300.)o+=(textureLod(tN3,w.zyx/2.7,0.).g-.47)*uCp.w*.45*smoothstep(300.,110.,t);}}return o*uCl.w;}
float dns(float d,float hp,float k){return smoothstep(0.,mix(uCl.z,uCl.y,hp)*k,d);}
// for others: how much cloud mist (0..1) lies at world place w. Needs the uniforms SK of sky.js: mat({uni:{...SK}, decl:CLOUDS, ...})
float mistAt(vec3 w){vec4 F=fld(w.xz,0.),v=vol(w,F,0.);return dns(v.x+fray(w,100.)*mix(.4,1.,F.w),F.w,1.);}
`
const HAZE = SKYV+`
const float uHz2=3e-6;
// light and shade of the air between the eye and t metres along d. col = what comes from behind
float hzD(vec3 d,float t){float k=d.y/uHz.y,x=k*t;return uHz.x*(1.+uFg.x*uGold)*exp(-max(uCam.y-CY,-60.)/uHz.y)*(abs(x)<1e-3?t:(1.-exp(-clamp(x,-30.,30.)))/k)+t*uHz2;}
vec3 hzC(vec3 d){vec3 h=normalize(vec3(d.x,max(d.y,.0)*.5+.03,d.z));float c=clamp(dot(normalize(d.xz+1e-6),normalize(uSun.xz))*.5+.5,0.,1.);${NAT ? 'return min(skyL(h),vec3(3.))*mix(vec3(.62,.74,.88),vec3(.92,.95,1.),pow(c,7.))*uHz.z;' : ''}return min(skyL(h),vec3(3.))*mix(mix(vec3(.27,.50,.70),uFg.w*vec3(.40,.50,.62),uGold),mix(vec3(.85,.95,1.05),uGhz,uGold),pow(c,mix(26.,uFg.y,uGold)))*uHz.z;}
vec3 hzF(vec3 d,float t){vec3 h=hzC(d);float c=clamp(dot(normalize(d.xz+1e-6),normalize(uSun.xz))*.5+.5,0.,1.);return mix(h,vec3(dot(h,vec3(.3,.5,.2)))*vec3(${REAL ? '.70,.80,.95' : '.76,.76,1.02'}),(.4*smoothstep(4000.,9000.,t)+${REAL ? '.5*smoothstep(12000.,20000.,t)' : '.4*smoothstep(15000.,26000.,t)'})*(1.-pow(c,mix(26.,uFg.y,uGold)))*(1.-uFg.z*uGold));}   // very far things lie in cooler air
uniform vec4 uNh;uniform float uLate;vec3 haze(vec3 c,vec3 d,float t){float o=hzD(d,t);vec3 e=exp(-o*vec3(.72,.95,1.30)),h=hzF(d,t);h=mix(h,vec3(dot(h,vec3(.3,.5,.2)))*uNh.rgb,(uNh.w+.22*uLate)*mix(.75,1.,uGold)*smoothstep(60000.,3000.,t));return c*e+h*(1.-e);}
`
const NOI = `float gn(vec2 p,float n){vec2 i=floor(p*n),f=fract(p*n);f=f*f*f*(f*(f*6.-15.)+10.);
#define Qq(a) h21(mod(i+a,n)+n*.37)
return mix(mix(Qq(vec2(0,0)),Qq(vec2(1,0)),f.x),mix(Qq(vec2(0,1)),Qq(vec2(1,1)),f.x),f.y);}
float gf(vec2 p,float n,int o){float s=0.,a=.5;for(int i=0;i<o;i++){s+=a*gn(p,n);n*=2.;p+=.13;a*=.5;}return s;}
// heap of round tops: every cell (nx by ny) carries one dome of its own size and height, domes melt into each other
float puff(vec2 p,vec2 n){p*=n;vec2 i=floor(p),f=fract(p);float o=0.;for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++){vec2 g=vec2(x,y),c=mod(i+g,n),r=g+.5+(h22(c+n.x*.71)-.5)*.86-f;float s=.66+.5*h21(c.yx+n.x*1.3),d=max(0.,1.-dot(r,r)/(s*s))*(.4+.8*h21(c+n.y*2.1));o+=pow(d,3.);}return pow(o,.33333);}
`
// ---- 1. the shape of the sea from above: x height of the tops over CLOUD_Y, y heaped or flat. Long calm rolls across the view (cells are longer along x)
const FLD = NOI+`uniform vec4 uA,uB;void main(){vec2 p=vU,w=vec2(gf(p,5.,4),gf(p+.31,5.,4))-.47,w2=vec2(gf(p,17.,3),gf(p+.57,17.,3))-.44;vec2 q=p+w*.11+w2*.022;
 float bk=smoothstep(uB.x,uB.y,gf(p+w*.10+.63,6.,4)*.62+gf(p+w2*.05+.21,14.,3)*.38);
 float A=puff(q,vec2(7.,11.)),B=puff(q+w2*.02+.21,vec2(16.,25.)),C=puff(q+.57,vec2(37.,52.)),lo=gf(q+.4,9.,4)-.47;
 float h=uA.x+uA.y*bk*(.30+.70*A)+uA.z*B*(.18+.82*bk)*(.35+.65*A)+uA.w*C*bk*(.3+.7*B)+lo*uB.z;o0=vec4(h,smoothstep(.12,.75,bk),0.,1.);}`
// ---- 2. the block, layer by layer: metres inside (0.5 = edge). Round billows of 130, 60 and 30 m sit on the shape
const VOA = `uniform sampler2D tH;uniform float uZ;uniform vec4 uD,uE2;void main(){vec4 h=textureLod(tH,vU,0.);float y=uZ*${VY}.+(${VB}.);vec3 q=vec3(vU*4.,y/1024.);vec3 w=vec3(textureLod(tN3,q*.5,0.).a,textureLod(tN3,q*.5+.37,0.).a,textureLod(tN3,q.yxz*.5+.71,0.).a)-.47;q+=w*vec3(.10,.10,.05);
 float a=textureLod(tN3,q,0.).g,b=textureLod(tN3,q*2.+.3,0.).g,c=textureLod(tN3,q*2.+.11,0.).b;float d=h.x-y+((a-.46)*uD.x+(b-.46)*uD.y+(c-.46)*uD.z)*mix(uD.w,1.,h.y);float fl=${VB}.+uE2.x-y+(a-.46)*uE2.y+(b-.46)*uE2.z;d=max(d,fl)+8.*exp(-abs(d-fl)/11.);o0=vec4(clamp(.5+d/96.,0.,1.),0.,0.,h.y);}`
// ---- 3. sun and sky inside the block
const VOB = `uniform sampler3D tA;uniform float uZ;uniform vec3 uLs;float dd(vec3 q){return smoothstep(0.,24.,(textureLod(tA,q,0.).r-.5)*96.)*step(q.z,1.02);}
void main(){vec3 q=vec3(vU,uZ),k=vec3(1./${VT}.,1./${VT}.,1./${VY}.);vec4 a=textureLod(tA,q,0.);float od=0.,j=h21(gl_FragCoord.xy+uZ*57.),p0=0.;for(int i=0;i<44;i++){float f=float(i+1),p1=5.*f+.24*f*f,t=mix(p0,p1,j);vec3 s=q+uLs.xzy*t*k;if(s.z>1.01)break;od+=dd(s)*(p1-p0);p0=p1;}
 float ao=0.;for(int n=0;n<7;n++){float an=float(n)*1.0472+.4;vec3 l=n==6?vec3(0.,0.,1.):normalize(vec3(cos(an),sin(an),n%2==0?.45:1.1));float o=0.;p0=0.;for(int i=0;i<5;i++){float p1=exp2(float(i)+2.6),t=(p0+p1)*.5;o+=dd(q+l*t*k)*(p1-p0);p0=p1;}ao+=exp(-o*.020)/7.;}
 o0=vec4(a.r,exp(-od*.055*.3),ao,a.a);}`
// ---- 4. true height of the top for the steps through empty air
const VOC = `uniform sampler3D tA;uniform float uN;void main(){float t=${VB}.,w=0.;for(int i=0;i<96;i++){float z=1.-(float(i)+.5)/uN;if(z<0.)break;vec4 a=textureLod(tA,vec3(vU,z),0.);w=a.a;if(a.r>.5){t=z*${VY}.+(${VB}.)+min((a.r-.5)*96.,3.);break;}}o0=vec4(t,w,0.,1.);}`
// ---- the cloud bodies of the evening sky, laid by hand: azimuth (sun -19, volcano 9), height of the flat base over the horizon (degrees), half width, thickness (degrees), depth (share of the width), cover
const B0 = 1500, CR = 16000
const BODY = [
  [-26,20,9,3,.38,1], [-12.5,22.4,5,1.4,.5,1], [-55,14.5,9,3,.42,1], [-30,11,5.5,2,.9,.9], [-38,7.6,6,1.5,1.2,.9], [-69,21,12,4.6,.4,1], [-58,8.5,7,2,1,1],
  [45,17.5,14,4.4,.34,1], [55,10.5,7,2.3,.9,1], [37,10.4,3.6,1.1,1,.8,0], [68,8,5,1.5,1.2,1], [80,20,12,4.6,.4,1],
  [31,35,13,3,.3,1], [16,31.5,4,1.2,.8,.9,0], [-9,31,4,1.4,.7,.9], [-33,43,10,4,.55,1], [60,44,11,4.5,.6,1], [5,62,10,4,.7,1], [-80,52,11,4.5,.7,1],
  [104,12,9,3,.9,1], [122,24,12,5,.7,1], [150,14,10,3.4,.9,1], [172,30,12,5,.7,1], [-165,13,11,4,.8,1], [-138,24,12,4.6,.7,1], [-112,12,9,3,.9,1], [-98,30,11,4.6,.6,1]]
const lobes = () => { let q = 20270101; const rn = () => { q = q+0x6D2B79F5|0; let t = Math.imul(q^q>>>15, 1|q); t = t+Math.imul(t^t>>>7, 61|t)^t; return ((t^t>>>14)>>>0)/4294967296 }, L = [], R = Math.PI/180
  for (const [az,el,w,th,dp,cv,on = 1] of BODY) { const D = B0/Math.tan(el*R), rx = D*Math.tan(w*R), rz = rx*dp, H = D*Math.tan(th*R), s = Math.sin(az*R), c = -Math.cos(az*R), cx = s*D, cz = c*D, tw = (rn()-.5)*.5, ct = Math.cos(tw), st = Math.sin(tw)
    const put = (u,v,r,h) => { if (!on) return; const a = (u*ct-v*st*dp)*rx, b = (v*ct*dp+u*st)*rx; L.push(cx-c*a+s*b, cz+s*a+c*b, r, h) }
    const n = 7+Math.round(w*.5), top = (rn()-.5)*.7; for (let i = 0;i < n;i++) { const u = (i+.5+(rn()-.5)*.9)/n*2-1, v = (rn()*2-1)*Math.sqrt(1-u*u)*.75, e = 1-.72*Math.abs(u-top)**1.4, k = .55+.6*rn(); put(u*.86, v, Math.min(rx, rz*1.5)*(.24+.34*e)*k*1.25, H*cv*Math.max(.16, e)*(.55+.55*rn())) }
    for (let i = 0;i < 3;i++) { const a = rn()*6.283; put(Math.cos(a)*.75, Math.sin(a)*.75, rx*(.45+.35*rn()), H*(.16+.16*rn())) } }
  return L }
// seen from above: how thick the cloud is over its flat base (m)
const CUM = `uniform sampler2D tLb;uniform int uNl;uniform vec2 uSc;void main(){vec2 p=(vU*2.-1.)*${f1(CR)},w=vec2(textureLod(tN3,vec3(p/7000.,.13),0.).a,textureLod(tN3,vec3(p/7000.,.63),0.).a)-.47,w2=vec2(textureLod(tN3,vec3(p/2300.,.33),0.).a,textureLod(tN3,vec3(p/2300.,.83),0.).a)-.47;vec2 w3=vec2(textureLod(tN3,vec3(p/620.,.23),0.).a,textureLod(tN3,vec3(p/620.,.73),0.).a)-.47;float s=0.,v1=0.;for(int i=0;i<uNl;i++){vec4 l=texelFetch(tLb,ivec2(i&63,i>>6),0);vec2 q=p-l.xy;float R=l.z*1.22;q+=w*min(R*1.5,1100.)+w2*min(R*1.3,420.)+w3*min(R*1.,190.);float v=1.-dot(q,q)/(R*R);if(v>0.){v1=max(v1,v*min(1.,.45+l.w/500.));float h=l.w*sqrt(v);h*=h;s+=h*h;}}
 float n=textureLod(tN3,vec3(p/5600.,.47),0.).r*.40+textureLod(tN3,vec3(p/2100.+.3,.21),0.).r*.34+textureLod(tN3,vec3(p/760.+.1,.61),0.).r*.26,e=smoothstep(.02,.42,v1+(n-.50)*1.35);float ro=length(p),sf=1.;{vec2 a=p/max(ro,1.),s1=normalize(uSun.xz),v1=vec2(.1564,-.9877);float lo=smoothstep(4200.,6000.,ro);sf=(1.-lo*smoothstep(.975,.992,dot(a,s1)))*(1.-lo*smoothstep(.972,.988,dot(a,v1)));}
 float q1=textureLod(tN3,vec3(p/5200.+.37,.77),0.).a*.55+textureLod(tN3,vec3(p/2400.+.1,.93),0.).r*.45,sc=smoothstep(uSc.x,uSc.x+.16,q1)*sf*smoothstep(3200.,5600.,ro)*(1.-smoothstep(.93,.975,dot(p/max(ro,1.),normalize(uSun.xz)))),m=textureLod(tN3,vec3(p/900.,.41),0.).r;
 float H=max(sqrt(sqrt(s))*e*(.62+.76*n),uSc.y*sqrt(sc)*smoothstep(.02,.45,sc+(m-.5)*.9));o0=vec4(H,e,0.,1.);}`
// ---- the high clouds: x sun, y shade (both times cover), z how much of them the air lets through, w cover
const HIC = NOI+SKYV+`uniform sampler2D tCu;uniform vec4 uHa,uHb,uHc,uHd,uHe,uHw;uniform vec4 uHi,uHf;uniform vec3 uHs;uniform vec2 uHo,uHo2;uniform float uHo3;const float RE=7.848e-8,B0=${f1(B0)},TH=1500.;
float tAt(float y,float h){return 2.*h/(y+sqrt(y*y+4.*RE*h));}
float gT=0.;
// metres inside the cloud -> density. Flat base, heads of 600, 220, 80 and 30 m, edges hard on the heads and torn elsewhere
float cu(vec3 p,bool fine,out float up){up=0.;float y=p.y-B0;if(y<-160.||y>TH)return 0.;vec3 w0=textureLod(tN3,p*vec3(1.,1.9,1.)/3300.+.15,0.).gba-.47,w1=textureLod(tN3,p*vec3(1.,1.6,1.)/1100.+.55,0.).gbr-.47;float H=textureLod(tCu,(p.xz+w0.xy*uHa.w*1.5+w1.xy*uHa.w*.5)/${f1(2*CR)}+.5,0.).r;if(H<4.||y>H+260.)return 0.;
 vec3 q=p+vec3(0.,p.x*.13,0.);if(fine)q+=(textureLod(tN3,q/2600.+.6,0.).gbr-.47)*uHa.w;float a=textureLod(tN3,q/4900.,0.).g-.47,b=textureLod(tN3,q/1750.+.3,0.).g-.47,s=smoothstep(.40,.60,textureLod(tN3,q.zxy/8300.+.1,0.).a);float k=min(1.,H/380.);
 up=H-y+(a*uHa.x+b*uHa.y)*k;float d=min(up*.8,(y+40.+a*110.+b*50.)*1.3),d0=d;if(fine&&d>-60.-uHw.y){d+=((textureLod(tN3,q/640.+.7,0.).g-.47)*uHa.z+(textureLod(tN3,q/230.,0.).g-.47)*uHa.z*.38)*mix(1.,1.7,s)*mix(.45,1.,k);}
 float o=smoothstep(0.,mix(uHe.z,uHe.w,s)*mix(.5,1.,k),d)*mix(1.,.55,s);if(fine&&uHw.x>0.){float h=smoothstep(-uHw.y,uHw.y*.5,d+w1.y*uHw.z);o=max(o,uHw.x*h*h*smoothstep(6.,150.,H)*smoothstep(.40,.62,textureLod(tN3,q.yzx*vec3(1.,.7,1.7)/1500.+.2,0.).a));}return o;}   // uHw: a thin veil round the heads, torn: how dense, how wide (m), how uneven (m)
void main(){vec3 d=hemD(vU);float mu=dot(d,uSun),y=max(d.y,.004),uq;vec3 o=vec3(0.);float Tr=1.;
 float F2=min(hg(mu,.5)*12.56,3.)*.5+.5,f1=min(hg(mu,.84)*5.,5.)*.5+min(hg(mu,.35)*12.56,2.)*.36+uHb.y*.24,f2=min(hg(mu,.5)*12.56,3.)*.5+.5;
 {float t0=tAt(y,B0-160.),t1=min(tAt(y,B0+TH),19000.);const int N=${FILM ? 240 : 96},R=3;float S=0.,A=0.,Ta=0.,dm=0.;if(t1>t0)for(int r=0;r<R;r++){float j=fract(ign(gl_FragCoord.xy)+float(r)*.618),dt=(t1-t0)/float(N),T1=1.;for(int i=0;i<N;i++){float t=t0+dt*(float(i)+j);vec3 p=vec3(d.x*t,d.y*t+RE*t*t,d.z*t);float e=cu(p,true,uq);if(e>.004){float up=uq,od=0.,l0=0.;for(int k=0;k<9;k++){float l1=38.*exp2(float(k)*.78),l=(l0+l1)*.5;vec3 q=p+normalize(uSun+vec3(0.,uHb.w,0.))*l;od+=cu(q,k<4,uq)*(l1-l0);l0=l1;}od*=uHb.x;float o2=0.;l0=0.;for(int k=0;k<5;k++){float l1=46.*exp2(float(k)*.95),l=(l0+l1)*.5;o2+=cu(p+uHs.xyz*l,k<3,uq)*(l1-l0);l0=l1;}float fo=exp(-o2*uHb.x*uHf.x);
   float s=exp(-od)*f1+exp(-od*.25)*uHo2.x*f2+exp(-od*.05)*uHo2.y+fo*uHf.y,a=mix(uHd.y,1.,exp(-max(up,0.)/uHd.z))*(1.-.22*e)*mix(uHf.z,uHf.w,fo),x=1.-exp(-e*uHb.x*dt);s/=1.+s*uHo3;S+=T1*x*s;A+=T1*x*a;dm+=T1*x*t;T1*=1.-x;if(T1<.01)break;}}Ta+=T1;}
  float n=1./float(R);S*=n;A*=n;Ta*=n;dm*=n;float cv=1.-Ta,fade=smoothstep(.07,.105,y);o+=vec3(S,A,exp(-(cv>0.?dm/cv:0.)/uHb.z)*cv)*fade;Tr*=1.-cv*fade;}
 vec2 sA=normalize(uSun.xz),pA=vec2(-sA.y,sA.x);
 {float t=tAt(y,4600.);vec2 p=d.xz*t+uHo*1.7,q=vec2(dot(p,pA),dot(p,sA));q+=(textureLod(tN3,vec3(q/52000.,.6),0.).a-.47)*vec2(9000.,14000.);
#define BN(q) (textureLod(tN3,vec3((q)/vec2(150000.,30000.),.17),0.).a*.52+textureLod(tN3,vec3((q)/vec2(46000.,9500.),.43),0.).r*.30+textureLod(tN3,vec3((q)/vec2(17000.,5200.),.71),0.).g*.18)
  float n=BN(q),m=BN(q+vec2(0.,1500.)),a=smoothstep(uHc.x,uHc.x+.17,n)*smoothstep(.006,.035,y)*smoothstep(uHe.x,uHe.y,y)*uHc.y,s=sat(.50+(n-m)*12.)*(.55+.45*f2)*mix(1.15,.62,a);float x=a*Tr;o+=vec3(s,.7,exp(-t/150000.))*x;Tr-=x;}
 {float t=tAt(y,9000.);vec2 p=(d.xz*t+uHo*2.3)/60000.,ax=vec2(sin(uHi.x),-cos(uHi.x)),q=vec2(dot(p,ax),dot(p,vec2(-ax.y,ax.x)))+20.;vec2 w=vec2(gn(q*.2,7.),gn(q*.2+.37,7.))-.5;q+=w*vec2(.5,.16)+(vec2(gn(q*.5+.2,9.),gn(q*.5+.67,9.))-.5)*vec2(.1,.035);
  float en=gf(q*vec2(.55,1.5)+w*.3+.6,3.,5),sm=gf(q*vec2(1.1,5.),4.,5),f1=gf(q*vec2(.9,11.)+.3,4.,5),f2=gf(q*vec2(1.9,37.)+.1,4.,4),fb=f1*.62+f2*.38,a=smoothstep(uHi.y,uHi.y+uHi.z,en)*(.16*sm+uHi.w*pow(smoothstep(.30,.78,fb),1.6)+.5*smoothstep(.55,.9,fb*.6+en*.55));
  a=sat(a)*smoothstep(.17,.44,y)*uHc.z;float s=.62*(.55+.45*F2)+.25;float x=a*Tr;o+=vec3(s,.55,exp(-t/190000.))*x;Tr-=x;}
 o0=vec4(o,1.-Tr);}`
export function makeSky(P) {
  const n = () => val(null), g = P.g, tL = n(), tD = n(), R = P.r
  // ---- pictures that are made once
  const LT = (w,h,x) => new T.WebGLRenderTarget(w, h, {type:T.HalfFloatType, depthBuffer:false, minFilter:T.LinearFilter, magFilter:T.LinearFilter, wrapS:T.RepeatWrapping, wrapT:T.RepeatWrapping, ...x}), mip = {generateMipmaps:true, minFilter:T.LinearMipmapLinearFilter}
  const S1 = FILM ? 640 : 320, SZ = FILM ? 80 : 40, SH = FILM ? 4096 : 2048
  const L3 = m => { const t = new T.WebGL3DRenderTarget(S1, S1, SZ, {type:T.UnsignedByteType, depthBuffer:false, generateMipmaps:m, minFilter:m ? T.LinearMipmapLinearFilter : T.LinearFilter, magFilter:T.LinearFilter}); t.texture.wrapS = t.texture.wrapT = T.RepeatWrapping; t.texture.wrapR = T.ClampToEdgeWrapping; return t }
  const qm = new T.Mesh(new T.BufferGeometry().setAttribute('position', new T.BufferAttribute(new Float32Array([-1,-1,0, 3,-1,0, -1,3,0]), 3))), qs = new T.Scene, qc = new T.Camera; qm.frustumCulled = false; qs.add(qm)
  const layers = (m,t) => { const mm = t.texture.generateMipmaps; qm.material = m; for (let i = 0;i < SZ;i++) { m.uniforms.uZ.value = (i+.5)/SZ; R.setRenderTarget(t, i); t.texture.generateMipmaps = mm && i === SZ-1; R.render(qs, qc) } t.texture.generateMipmaps = mm }
  const r0 = LT(1024, 1024), rF = LT(1024, 1024, mip), rV = L3(true), rH = LT(SH, SH, {wrapS:T.ClampToEdgeWrapping, wrapT:T.ClampToEdgeWrapping}), rS = LT(1024, 512, {wrapT:T.ClampToEdgeWrapping})
  const fldM = fmat(FLD, {uA:v4(-73, 78, 21, 2), uB:v4(.38, .57, 28, 0)}), voA = fmat(VOA, {tH:val(r0.texture), uZ:val(0), uE2:v4(48, 190, 90, 0), uD:v4(115, 40, 15, .8)}), voB = fmat(VOB, {tA:n(), uZ:val(0), uLs:SK.uLs}), voC = fmat(VOC, {tA:val(rV.texture), uN:val(SZ)})
  const sea = () => { const a = L3(false); voB.uniforms.tA.value = a.texture; P.pass(fldM, r0); layers(voA, a); layers(voB, rV); P.pass(voC, rF); a.dispose() }; sea(); SK.tF.value = rF.texture; SK.tV.value = rV.texture
  const lb = lobes(), nl = lb.length/4, lh = Math.ceil(nl/64), ld = new Float32Array(64*lh*4); ld.set(lb); const tLb = new T.DataTexture(ld, 64, lh, T.RGBAFormat, T.FloatType); tLb.needsUpdate = true
  const rC = LT(FILM ? 2048 : 1024, FILM ? 2048 : 1024, {wrapS:T.ClampToEdgeWrapping, wrapT:T.ClampToEdgeWrapping}), cumM = fmat(CUM, {tLb:val(tLb), uNl:{value:nl}, uSc:val(new T.Vector2(.60, 190))}); P.pass(cumM, rC)
  const hicM = fmat(HIC, {tCu:val(rC.texture), uHo2:val(new T.Vector2(.14, .035)), uHo3:val(.85), uHa:v4(420, 220, 165, 300), uHb:v4(.025, 1, 32000, .2), uHc:v4(.46, .36, .37, 0), uHd:v4(0, .72, 240, .55), uHe:v4(.26, .09, 90, 240), uHw:v4(.08, 200, 340, 0), uHo:val(new T.Vector2(-14000, 22000)), uHi:v4(-1.25, .40, .26, 1), uHf:v4(.7, .38, .66, 1.3), uHs:val(dir(-95, -4))})
  const high = () => { P.pass(cumM, rC); const k = FILM ? 8 : 4, c = SH/k; R.setRenderTarget(rH); qm.material = hicM; rH.scissorTest = true; for (let i = 0;i < k*k;i++) { rH.scissor.set(i%k*c, (i/k|0)*c, c, c); R.setRenderTarget(rH); R.render(qs, qc); R.getContext().flush() } rH.scissorTest = false }; high(); SK.tHi.value = rH.texture
  const artM = fmat(ART+`uniform float uLow,uMood,uGold;void main(){float a=(vU.x-.5)*6.2831853,v=vU.y*2.-1.,b=sign(v)*v*v*1.5707963;o0=vec4(skyArt(vec3(cos(b)*cos(a),sin(b),cos(b)*sin(a)),uLow,uMood,uGold),1.);}`, {uGl:SK.uGl, uLow:SK.uLow, uMood:SK.uMood, uGold:SK.uGold}); SK.tSk.value = rS.texture
  { // r: where rock stands in the clouds they climb a little (distance to the ridge, the pillar, the great cliff). g: the clouds stay below the ride
    const W = 180, H = 260, d = new Uint8Array(W*H*2), way = [], cap = []; for (let s = 78;s < K.zone('jump1').b+45;s += 4) { const kind = K.zoneAt(s).id; if (kind !== 'jump1' || s < K.zone('jump1').a+4) { const o = K.at(s); way.push([o.x, o.z, 15]) } }
    for (let s = K.CLIFF.a;s < K.CLIFF.b;s += 5) { const o = K.at(s, K.CLIFF.t(s)+4); way.push([o.x, o.z, 17]) }
    for (let s = 90;s < K.LEN;s += 6) { const o = K.at(s); if (K.zoneAt(s).id !== 'flip' || s < K.zone('flip').a+60) cap.push([o.x, o.z, o.y-CLOUD_Y-19]) }
    for (let j = 0;j < H;j++) for (let i = 0;i < W;i++) { const x = -300+(i+.5)/W*720, z = -960+(j+.5)/H*1040; let m = 0, c = 60; for (const [a,b,h] of way) { const q = Math.hypot(x-a, z-b); m = Math.max(m, h*Math.exp(-((Math.max(0, q-14)/30)**2))) } for (const [a,b,h] of cap) c = Math.min(c, h-9+Math.max(0, Math.hypot(x-a, z-b)-22)*.42); const e = Math.min(i, j, W-1-i, H-1-j); if (e < 2) c = 60; d[(j*W+i)*2] = Math.min(255, m/40*255); d[(j*W+i)*2+1] = Math.max(0, Math.min(255, (c+20)/80*255)) }
    const t = new T.DataTexture(d, W, H, T.RGFormat, T.UnsignedByteType); t.minFilter = t.magFilter = T.LinearFilter; t.unpackAlignment = 1; t.needsUpdate = true; SK.tRm.value = t }
  // which evening: rose at the waterfall, clear blue before and after. Known from the place of the bike
  const path = []; for (let s = 0;s < K.LEN;s += 12) { const o = K.at(s); path.push([o.x, o.y, o.z, s]) }
  const ss = (a,b,x) => { x = Math.min(1, Math.max(0, (x-a)/(b-a))); return x*x*(3-2*x) }, lowAt = s => ss(60, 235, s), moodAt = s => ss(60, 235, s)*(1-.6*ss(405, 522, s)), goldAt = s => NAT ? 0 : ss(600, 770, s), lateAt = s => NAT ? 0 : ss(785, 815, s); let mood = -1, auto = true
  if (NAT) { SK.uNh.value.set(.80, .84, .90, .3); SK.uCs.value.set(1.5, SK.uCs.value.y, 1.2, .6) }
  const setMood = () => { if (NAT) { SK.uLow.value = SK.uMood.value = 0; auto = false; SK.uGold.value = SK.uLate.value = 0 } if (auto) { const b = U.uBike.value; let q = 1e9, s = 0, q2 = 1e9, s2 = 0; for (const a of path) { const e = Math.hypot(a[0]-b.x, a[1]-b.y, a[2]-b.z); if (e < q) { q2 = q; s2 = s; q = e; s = a[3] } else if (e < q2) { q2 = e; s2 = a[3] } } if (Math.abs(s2-s) < 13) s = (s*q2+s2*q)/(q+q2+1e-6); SK.uLow.value = lowAt(s); SK.uMood.value = moodAt(s); SK.uGold.value = goldAt(s); SK.uLate.value = lateAt(s) } const now = SK.uLow.value*1.37+SK.uMood.value+2*SK.uGold.value; if (Math.abs(now-mood) > .0015) { mood = now; P.pass(artM, rS) } }
  // ---- light map for reflections and soft light
  const COL = `vec3 cloS(vec3 d,float M,float Gd){float mu=max(dot(d,uSun),0.),c=clamp(dot(normalize(d.xz+1e-5),normalize(uSun.xz))*.5+.5,0.,1.);${NAT ? 'return mix(vec3(1.18,1.02,.83),vec3(2.1,1.58,1.02),pow(c,5.))+vec3(.7,.50,.28)*pow(mu,16.);' : ''}return mix(mix(mix(vec3(1.20,.94,.80),vec3(1.50,.84,.60),M),mix(vec3(2.0,1.08,.54),vec3(2.2,1.02,.44),M),pow(c,5.)),mix(vec3(1.75,1.10,.66),vec3(2.1,1.1,.42),pow(c,5.)),Gd)+vec3(.7,.30,.06)*pow(mu,16.);}
vec3 cloA(vec3 d,float M,float Gd){float c=clamp(dot(normalize(d.xz+1e-5),normalize(uSun.xz))*.5+.5,0.,1.);${NAT ? 'return mix(vec3(.20,.245,.325),vec3(.36,.355,.37),pow(c,3.));' : ''}return mix(mix(mix(vec3(.36,.43,.62),vec3(.58,.54,.62),pow(c,3.)),mix(vec3(.36,.30,.42),vec3(.60,.43,.54),pow(c,3.)),M),mix(vec3(.42,.40,.50),vec3(.64,.49,.46),pow(c,3.)),Gd);}
`
  const envM = fmat(ART+SKYV+COL+`uniform sampler2D tHi;uniform vec4 uSky;void main(){vec3 d=uvDir(vU);const float M=.35;vec3 L=skyArt(d,M,M,0.);if(d.y>.0){vec4 h=textureLod(tHi,hemE(d),0.);vec3 q=h.x*cloS(d,M,0.)+h.y*cloA(d,M,0.);L=L*(1.-h.a*uSky.x)+q*uSky.x;}else{float c=clamp(dot(normalize(d.xz+1e-5),normalize(uSun.xz))*.5+.5,0.,1.);vec3 fl=${NAT ? 'mix(vec3(.24,.28,.35),vec3(.80,.68,.52),pow(c,5.))' : 'mix(vec3(.38,.39,.52),vec3(1.15,.80,.66),pow(c,3.))'};L=mix(L,fl,smoothstep(0.,-.10,d.y));}o0=vec4(L*1.15,1.);}`, {uGl:SK.uGl, tHi:SK.tHi, uSky:SK.uSky, tSk:SK.tSk})
  // ---- the walk through the sea of clouds, half size. o0 light + what shines through, o1 mean distance, distance where it begins, distance of the solid thing
  const m = fmat(GB+CLOUDS+`uniform vec2 uOff;uniform vec4 uL1,uL2,uL3,uL4;void main(){ivec2 f=ivec2(gl_FragCoord.xy)*2+ivec2(uOff),mxp=ivec2(uRes)-1;f=min(f,mxp);float z=texelFetch(tG3,f,0).z;if(z>0.&&z<60.){for(int k=0;k<4;k++){float q=texelFetch(tG3,min(ivec2(gl_FragCoord.xy)*2+ivec2(k&1,k>>1),mxp),0).z;if(q<=0.){z=0.;break;}z=max(z,q);}}
 vec2 uv=(vec2(f)+.5)/uRes;vec3 d=ray(uv);float mx=z>0.?z:9e4,mu=dot(d,uSun),j=ign(gl_FragCoord.xy);vec3 L=vec3(0.);float Tr=1.,cd=0.,cw=0.,cf=1e6,rk=sunRoad(d)*uRoad.x;
 float a=(CT-uCam.y)/d.y,b=(CB-uCam.y)/d.y,t0=0.,t1;if(uCam.y>CT){t0=d.y<-.0004?a:-1.;t1=d.y<-.0004?b:0.;}else if(uCam.y<CB){t0=d.y>0.?b:-1.;t1=a;}else{t1=d.y<0.?b:a;}
 float mp=max(mu,0.),gw=pow(mp,7.),ph=.62+uCs.z*(min(hg(mu,.72)*3.2,2.2)+.5*hg(mu,.3)*12.56*.3);
 vec3 sC=mix(uL1.rgb,uL2.rgb,gw)*uCs.x*mix(mix(.55,.95,uGold),1.,smoothstep(-.1,.75,mu)),aT=mix(uL3.rgb,uL3.rgb*vec3(1.2,1.06,1.),gw)*uCs.y,aB=uL4.rgb*uCs.y,rd=vec3(1.)*(1.+uPa.w*smoothstep(.955,1.,dot(normalize(d.xz+1e-6),normalize(uSun.xz)))),s2=dot(sC,vec3(.3,.6,.1))*mix(vec3(.55,.68,1.10),vec3(.56,.60,.86),uMood);
 if(d.y<-.0004||uCam.y<CT)if(t0>=0.&&t0<mx){t1=min(min(t1,mx),60000.);float t=t0+j*max(2.,t0*.010);
  for(int i=0;i<${FILM ? 300 : 92};i++){if(t>=t1||Tr<.012)break;vec3 p=uCam+d*t;p.y+=t*t*6.83e-8;float px=t*uPx*1.2,lod=max(log2(max(px,1.)/8.)+.3,0.);vec4 F=fld(p.xz,lod);float gap=p.y-CY-F.x-mix(14.,${FILM ? '46.' : '30.'},smoothstep(5200.,2200.,t));
   float fine=max(${FILM ? '1.2,t*.0055' : '1.8,t*.0112'});float jr=.6+.8*fract(j+float(i)*.6180340);if(gap>fine){t+=max(fine,gap*${FILM ? '.34' : '.5'}/(abs(d.y)+.42))*jr;continue;}
   float cm=uCm.x*smoothstep(110.,260.,t)+uCm.y*smoothstep(420.,900.,t);${FILM ? 'vec4 v=vol(p,F,lod);if(cm>.01)v=mix(v,vol(p,F,lod+2.7),cm);' : 'vec4 v=vol(p,F,lod+1.9*cm);'}bool det=t<5200.;float q=v.x,nr=smoothstep(uNr.w,uNr.w*.2,t),fa=mix(mix(uNq.x,uNq.y,smoothstep(350.,1100.,t)),1.,v.w)*mix(.35,1.,smoothstep(.25,.85,v.y))*smoothstep(5200.,2600.,t)*mix(1.,uNr.z*(1.-uNq.z*uGold),nr),ks=mix(mix(1.,uNr.y,nr),1.,cm),ex=uCl.x*mix(1.,uNr.x,nr${FILM ? '*(1.-.6*cm)' : ''});fa*=1.-cm;if(${FILM ? 'det' : 't<1500.'}&&q>-40.&&q<70.)q+=fray(p,t)*fa;
   float de=dns(q,v.w,ks)*smoothstep(CB,CB+14.,p.y);if(de>.003&&t<900.){float c=rise(p.xz).y,y=p.y-CY;if(uCg.w<.5)de*=smoothstep(c+15.,c-3.,y);else if(y>c-60.){vec3 w=(p+vec3(uT*2.1,-uT*.5,uT*1.2))*vec3(1.,1.3,1.)*uCg.x;float n=textureLod(tN3,w,0.).g,n2=textureLod(tN3,w*2.9+.3,0.).g,nl=textureLod(tN3,w+uLs*16.*uCg.x,0.).g,nm=textureLod(tN3,w*2.9+.3+uLs*18.*uCg.x,0.).g;${FILM ? 'float n3=0.,nk=0.;if(t<700.){float f3=smoothstep(700.,350.,t);vec3 w3=w*8.3+.6,l3=uLs*6.*uCg.x*8.3;n3=(textureLod(tN3,w3,0.).g-.47)*f3+(textureLod(tN3,w*23.+.2,0.).g-.47)*.45*f3;nk=(textureLod(tN3,w3+l3,0.).g-.47)*f3+(textureLod(tN3,w*23.+.2+l3*1.4,0.).g-.47)*.45*f3;}c+=n3*uCg.y*uNq.w;' : 'const float n3=0.,nk=0.;'}float nw=smoothstep(800.,250.,t),we=mix(1.,uNe.x,nw);c+=(n-.47)*uCg.y+((n2-.47)*.4+n3*uNe.z*nw)*mix(1.,uNe.y,nw)*uCg.y-uCg.z;de*=smoothstep(c+10.*we,c-5.*we,y);float li=sat(.45+((n-nl)*1.+(n2-nm)*.45+(n3-nk)*.4*min(uNq.w*4.,1.))*uLi*(1.-cm)),k=smoothstep(c-42.,c-4.,y);v.y=mix(v.y,mix(.52,1.,li),k);v.z=mix(v.z,mix(.35,1.,sat(.5+(n-.47)*1.6+(n2-.47)*.7)),k);}}float dt=fine*mix(1.7,1.,smoothstep(.0,.3,de))*(1.+(1.-Tr)*1.6);
   if(de>.003){float sg=de*ex,o2=0.;
    ${FILM ? 'if(t<1500.){vec3 r=p+uLs*8.;o2+=dns(vol(r,F,0.).x+fray(r,t)*fa,v.w,ks)*11.;r=p+uLs*21.;o2+=dns(vol(r,F,0.).x+fray(r,t)*fa,v.w,ks)*15.;o2*=uCl.x*uSky.w*smoothstep(1500.,900.,t);}else o2=0.;' : 'if(t<800.){vec3 r=p+uLs*14.;o2=dns(vol(r,F,0.).x+fray(r,t)*fa,v.w,ks)*26.*uCl.x*uSky.w*smoothstep(800.,500.,t);}'}
    float g=max(v.y,.0008)*exp(-o2*.3),T1=pow(g,6.),T2=pow(g,1.7),T3=pow(g,.5);float ao=v.z*mix(1.,.45+.9*smoothstep(CB+8.,CB+uCp.z,p.y),uCp.y),pw=1.-.35*exp(-sg*26.);
    float sn=mix(sunny(p.xz),1.,.2*uGold);vec3 S=sC*T1*ph*pw*sn*rd;S/=1.+uSh*max(S.r,S.g);vec3 am=mix(aB,aT,ao)*(.35+.65*ao);if(rk>.002){float k=rk*mix(1.,sn,uRoad.w);S*=1.+uRd2.x*k*vec3(1.12,.98,.70)*T2+uRd2.z*pow(rk,4.)*smoothstep(-.06,-.012,d.y);am*=1.+uRd2.y*rk*vec3(1.35,.95,.62);}S+=s2*mix(1.,sn,.5)*(T2*.10+T3*.02)*uCs.w+am;
    float e=exp(-sg*min(dt,t1-t));L+=Tr*S*(1.-e);cd+=t*Tr*(1.-e);cw+=Tr*(1.-e);Tr*=e;if(cf>9e5&&Tr<.985)cf=t;}
   else dt=max(dt,-v.x*.2/(abs(d.y)+.5));t+=dt*jr;}
  if(t<t1*.75&&Tr>.0){L+=Tr*(mix(aB,aT,.5)+sC*.05);cd+=t*Tr;cw+=Tr;cf=min(cf,t);Tr=0.;}}
 if(cw>.02){float D=cd/cw;vec3 p=uCam+d*D;p.y+=D*D*6.83e-8;vec2 q=p.xz+wind()*1.4;float n=textureLod(tN3,vec3(q/vec2(1500.,820.),.27),0.).a-.47,n2=${FILM ? 'textureLod(tN3,vec3(q/vec2(520.,300.),.63),0.).a-.47' : '0.'},y=p.y-CY-uCf.x-(n*1.6+n2*.7)*uCf.z,o=uCm.z*smoothstep(160.,800.,D)*exp(-clamp(y/uCf.y,-1.6,8.))*min(.45/(abs(d.y)+.05),2.2)*(.55+1.6*smoothstep(-.06,.16,n+n2*.4));
  o=uCm.w*(1.-exp(-o));vec3 fM=(mix(sC,vec3(dot(sC,vec3(.3,.6,.1)))*vec3(1.15,.97,.82),.45)*(.15*ph)*(1.+.7*uRd2.y*rk)+aT*(1.+.5*uRd2.y*rk*vec3(1.35,.95,.62))+s2*.06)*uCf.w;L=mix(L,fM*(1.-Tr),o);}
 o0=vec4(L,Tr);o1=vec4(cw>0.?cd/cw:0.,cf,z>0.?z:2e5,1.);}`, {...g, ...SK, uOff:val(new T.Vector2)}, 2)
  // colours of the sea in the two evenings: sunlit away from the sun, sunlit against the sun, shade open to the sky, deep hollows
  const seaC = NAT ? {uL1:[[1.30,1.08,.82]], uL2:[[3.0,2.15,1.25]], uL3:[[.080,.108,.158]], uL4:[[.026,.037,.061]]} : {uL1:[[1.25,.82,.58], [1.12,.69,.48], [1.25,.72,.37]], uL2:[[1.9,.96,.46], [3.2,1.34,.54], [1.95,.80,.25]], uL3:[[.16,.196,.31], [.112,.143,.236], [.087,.102,.182]], uL4:[[.078,.100,.158], [.062,.080,.146], [.050,.060,.118]]}
  const seaCol = (M,g) => { for (const k in seaC) { const [a,b = a,c = a] = seaC[k]; m.uniforms[k].value.set(...a.map((x,i) => { x += (b[i]-x)*M; return x+(c[i]-x)*g }), 0) } }
  // ---- everything together, full size
  const comp = fmat(GB+CLOUDS+HAZE+COL+`uniform sampler2D tC,tL,tD,tHi;uniform vec2 uOff;uniform float uBand;
uniform vec4 uRa,uGl,uGs;
float rays(vec3 d){vec3 a=normalize(cross(uSun,vec3(0.,1.,0.))),b=cross(a,uSun);float l=acos(clamp(dot(d,uSun),-1.,1.)),k=smoothstep(uRa.y,uRa.z,l)*smoothstep(uRa.w,uRa.z,l);if(k<=0.)return 1.;vec2 v=normalize(vec2(dot(d,a),dot(d,b)));float n=textureLod(tN3,vec3(v*.55,.31+uT*.0006),0.).a*.6+textureLod(tN3,vec3(v*1.7,.77-uT*.0009),0.).a*.4;return 1.+uRa.x*k*clamp((n-.47)*6.,-1.,1.);}
vec3 heaven(vec3 d){float mu=dot(d,uSun);vec3 o=skyL(d)*rays(d);float az=clamp(dot(normalize(d.xz+1e-6),normalize(uSun.xz)),-1.,1.),aw=uLate*smoothstep(.97,.72,az);o=mix(o,dot(o,vec3(.3,.55,.15))*mix(vec3(1.42,.92,.78),vec3(1.10,.93,1.10),smoothstep(.12,.42,d.y)),.55*aw);if(d.y>.0){vec4 h=textureLod(tHi,hemE(drf(d)),0.);if(uLate>0.){vec2 b=normalize(d.xz+1e-6)-vec2(.7071,-.7071);h*=1.-uLate*smoothstep(.42,.26,length(b))*smoothstep(.19,.24,d.y)*smoothstep(.56,.48,d.y);}if(h.a>.001){float M=mix(uLow,uMood,smoothstep(.17,.44,d.y));vec3 q=h.x*mix(cloS(d,M,uGold),vec3(1.95,.93,.62),aw*.8)+h.y*mix(cloA(d,M,uGold),vec3(.52,.37,.49),aw*.85);float th=h.z/h.a;q=mix(o*h.a,q,mix(1.,th,.8));o=o*(1.-h.a*uSky.x)+q*uSky.x;}}
 return o+vec3(1.,.93,.82)*(900.*uSky.y*smoothstep(.99993,.99998,mu))+${NAT ? 'vec3(1.2,1.06,.84)' : 'vec3(1.25,.92,.56)'}*uGl.z*exp(-sqrt(max(2.-2.*mu,0.))*uGs.x)+${NAT ? 'vec3(1.15,.98,.72)*.35*exp(-sqrt(max(2.-2.*mu,0.))*uGs.z);}' : ''}${NAT ? '//' : ''}mix(vec3(1.2,.72,.36),vec3(1.2,.58,.20),uGold)*(uGs.y*mix(.4,1.,uLow)*mix(1.,uGs.w,uGold))*exp(-sqrt(max(2.-2.*mu,0.))*uGs.z);}
// mist in the valleys (rings round the middle of the ride) and the cloud across the flank of the volcano: true transparency, soft where hills cut them. xyz light, w cover, t_ = distance
uniform vec4 uVm,uFk;
float vm(vec2 u,float s){float x=u.x*16.,k=s*7.3;vec2 w=vec2(textureLod(tN3,vec3(x,u.y*.3,s),0.).a,textureLod(tN3,vec3(x,u.y*.3,s+.4),0.).a)-.47;float h=.22+1.25*smoothstep(.36,.66,textureLod(tN3,vec3(x*.5+k,s,.3),0.).a),d=1.-max(u.y+w.y*.5,0.)/h;x+=w.x*.15;d+=(textureLod(tN3,vec3(x,u.y*.15,s+.2),0.).r-.5)*1.1+(textureLod(tN3,vec3(x*2.,u.y*.26,s+.6),0.).g-.5)*.55;return d;}
float cyl(vec3 d,float D){vec2 o=uCam.xz-vec2(60.,-330.);float a=dot(d.xz,d.xz),b=dot(o,d.xz);return (-b+sqrt(max(b*b-a*(dot(o,o)-D*D),0.)))/max(a,1e-6);}
vec4 ring(vec3 d,float D,float H,float s,float zf,out float t){t=cyl(d,D);if(t>zf||abs(d.y)>.2)return vec4(0.);vec3 p=uCam+d*t;vec2 u=vec2(atan(p.x-60.,-330.-p.z)/6.28318,(p.y-CY+D*D*6.8e-8)/H);if(u.y<-.9||u.y>1.9)return vec4(0.);float c=vm(u,s),a=smoothstep(uVm.x,uVm.x+uVm.y,c)*uVm.z*smoothstep(-.9,-.4,u.y)*smoothstep(0.,D*.07,zf-t);if(a<.003)return vec4(0.);float l=sat(.45+(c-vm(u+vec2(-.0011,.16),s))*.9+.25*u.y);return vec4(mix(cloA(d,uLow,uGold)*(.50+.22*l),cloS(d,uLow,uGold),l*l*uVm.w)*${REAL ? 'mix(vec3(.85,.955,.98),vec3(.94,.945,.96),pow(clamp(dot(normalize(d.xz+1e-6),normalize(uSun.xz)),0.,1.),6.))' : 'vec3(.86,.95,.92)'}+vec3(1.3,.98,.58)*(pow(sunRoad(d),5.)*uRoad.x*uRd2.w*l*l),a);}
vec2 cl(vec2 q){float x=q.x/436.;float e=smoothstep(-.5,5.,x)*smoothstep(25.,13.,x)+.75*smoothstep(-13.,-9.5,x)*smoothstep(-2.5,-6.,x);vec2 w=vec2(textureLod(tN3,vec3(q/4100.,.21),0.).a,textureLod(tN3,vec3(q/4100.,.71),0.).a)-.47;q+=w*vec2(900.,420.);
 float y0=uFk.x+(x>-2.?0.:-120.)+w.x*260.,h=(210.+760.*smoothstep(.36,.66,textureLod(tN3,vec3(q.x/5200.,.33,.57),0.).a))*(.35+.65*e),d=q.y>y0?1.-(q.y-y0)/h:1.-(y0-q.y)/150.;
 d+=(textureLod(tN3,vec3(q.x/4600.,q.y/2900.,.37),0.).r-.5)*1.25+(textureLod(tN3,vec3(q.x/2900.,q.y/1900.,.13),0.).g-.5)*.75+(textureLod(tN3,vec3(q.x/1900.,q.y/1400.,.83),0.).b-.5)*.3;return vec2(d-.9*(1.-e),(q.y-y0)/h);}
vec4 flank(vec3 d){float t=cyl(d,19500.);vec3 p=uCam+d*t;float a0=atan(p.x-60.,-330.-p.z)-${f1((K.SUN_AZ+28)*Math.PI/180)};vec2 q=vec2(a0*25000.,p.y/.78);if(q.y<600.||q.y>2300.||a0<-.262||a0>.47)return vec4(0.);vec2 c=cl(q);float a=smoothstep(uFk.z,uFk.z+uFk.w,c.x)*uFk.y;if(a<.003)return vec4(0.);float l=sat(.42+(c.x-cl(q+vec2(-110.,90.)).x)*1.1+.35*c.y);return vec4(haze(mix(cloA(d,uLow,uGold)*(.62+.25*l),cloS(d,uLow,uGold)*.85,l*l*.75)${REAL ? '*vec3(.94,.97,1.)' : ''},d,9000.),a);}
void main(){ivec2 px=ivec2(gl_FragCoord.xy);vec4 c=texelFetch(tC,px,0);float z=texelFetch(tG3,px,0).z;vec3 d=ray(vU);float zf=z>0.?z:2e5;
 // clouds from the half size picture: the neighbours that saw the same thing count
 vec2 q=(vec2(px)-uOff)*.5,b=floor(q),f=q-b;vec4 v=vec4(0.);float w=0.,cd=0.;ivec2 hi=textureSize(tL,0)-1;
 for(int k=0;k<4;k++){ivec2 o=ivec2(k&1,k>>1),i=clamp(ivec2(b)+o,ivec2(0),hi);vec4 D=texelFetch(tD,i,0),l=texelFetch(tL,i,0);if(zf<D.y*.9)l=vec4(0.,0.,0.,1.);float s=(o.x==1?f.x:1.-f.x)*(o.y==1?f.y:1.-f.y)+.02;s*=1./(.03+abs(log(D.z/zf)));v+=l*s;cd+=D.x*s;w+=s;}v/=w;cd/=w;
 vec3 o=z>0.?haze(c.rgb,d,z):heaven(d);if(z>3000.)o*=mix(1.,rays(d),smoothstep(3000.,14000.,z)*.7);if(z<=0.&&d.y<.0)o=haze(vec3(.10,.10,.17),d,min(-(uCam.y-CB+60.)/d.y,6e4));
 if(uLate>0.&&z>300.&&z<7000.){float y=uCam.y+d.y*z+z*z*6.83e-8-CY+(textureLod(tN3,vec3((uCam.xz+d.xz*z)/620.,.41+uT*.0006),0.).a-.47)*62.,f=uLate*.5*exp(-max(y+8.,0.)/15.)*smoothstep(300.,1000.,z)*smoothstep(7000.,3500.,z);o=mix(o,mix(cloA(d,uLow,uGold),cloS(d,uLow,uGold),.13)*vec3(.86,.78,.90),f);}   // warm haze at the feet of the near hills in the last light
 if(zf>19500.&&uBand>0.){vec4 k=flank(d);o=mix(o,k.rgb,k.a*uBand);}
 vec4 rg[3];float rt[3];if(uBand>0.){rg[0]=ring(d,8300.,170.,.81,zf,rt[0]);rg[1]=ring(d,4950.,105.,.47,zf,rt[1]);rg[2]=ring(d,2850.,62.,.13,zf,rt[2]);for(int i=0;i<3;i++)if(rg[i].a>0.){rg[i].rgb=haze(rg[i].rgb,d,rt[i]);o=mix(o,rg[i].rgb,rg[i].a*uBand);}}
 if(v.a<.9995){vec3 e=exp(-hzD(d,max(cd,1.))*(.25+.75*smoothstep(200.,2600.,cd)+1.6*smoothstep(1800.,7000.,cd))*vec3(.72,.95,1.30));o=o*v.a+v.rgb*e+hzC(d)*(1.-e)*(1.-v.a);if(uBand>0.)for(int i=0;i<3;i++)if(rg[i].a>0.)o=mix(o,rg[i].rgb,rg[i].a*uBand*(1.-v.a)*smoothstep(rt[i]*.9,rt[i]*1.2,cd));}
 // thin mist near us with the shadows of trees and gates in it
 {float mu=dot(d,uSun),tm=min(zf,150.),j=ign(gl_FragCoord.xy),T1=1.;vec3 S=vec3(0.),sc=sunAt(uCam.y)*${NAT ? 'vec3(.92,1.,1.15)' : 'vec3(1.,.84,.72)'}*PI*(hg(mu,.74)*.8+.03),am=irr(vec3(0.,1.,0.))*.32;const int N=${FILM ? 24 : 6};float p0=0.,mb=1.+1.5*smoothstep(-70.,0.,uCam.z);
  for(int i=0;i<N;i++){float f=(float(i)+1.)/float(N),p1=tm*f*f,dt=p1-p0,t=p0+dt*fract(j+float(i)*.618);p0=p1;vec3 p=uCam+d*t;float n=textureLod(tN3,(p+vec3(uT*1.9,-uT*.3,uT))*vec3(.013,.022,.013),0.).r;float de=uHz.w*mb*(.25+2.2*smoothstep(.45,.85,n));float e=exp(-de*dt);S+=T1*(1.-e)*(sc*shad1(p)+am);T1*=e;}o=o*T1+S;}
 o0=vec4(o,1.);}`, {...g, ...SK, tC:n(), tL, tD, uOff:m.uniforms.uOff})
  return {
    mist:true, k:SK, m, hicM, cumM, comp, envM, artM, seaC, sea, high, fld:fldM.uniforms, vo:voA.uniforms, hi:hicM.uniforms, rF, rV, rH, art() { mood = -1 }, setAuto(a) { auto = a },
    size(w,h,P) { this.t?.dispose(); this.t = P.LT(w/2, h/2, {count:2, minFilter:T.NearestFilter, magFilter:T.NearestFilter}); this.t.textures[1].type = T.FloatType; tL.value = this.t.textures[0]; tD.value = this.t.textures[1] },
    env(P) { setMood(); P.pass(envM, P.rEnv) },
    render(P,src,dst) { setMood(); seaCol(SK.uLow.value*.75+SK.uMood.value*.25, SK.uGold.value); const k = P.film ? U.uSub.value : (U.uSub.value || P.frame); m.uniforms.uOff.value.set(k&1, k>>1&1); P.pass(m, this.t); P.pass(comp, dst, {tC:src.texture}) }
  }
}
