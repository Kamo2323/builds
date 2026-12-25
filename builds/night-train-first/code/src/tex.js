// Procedural material textures, drawn once by the GPU at load. No image files.
import * as THREE from 'three'
import {NOISE,FSQ_V} from './glsl.js'
const cam=new THREE.OrthographicCamera(-1,1,1,-1,0,1),quad=new THREE.Mesh(new THREE.PlaneGeometry(2,2)),sc=new THREE.Scene();quad.frustumCulled=false;sc.add(quad)
export function pass(renderer,mat,target){quad.material=mat;renderer.setRenderTarget(target);renderer.render(sc,cam)}
export function bake(renderer,[sx,sy],[w,h],code){
  const run=mode=>{
    const rt=new THREE.WebGLRenderTarget(w,h,{depthBuffer:false,generateMipmaps:true,minFilter:THREE.LinearMipmapLinearFilter,magFilter:THREE.LinearFilter,wrapS:THREE.RepeatWrapping,wrapT:THREE.RepeatWrapping,anisotropy:16})
    const m=new THREE.ShaderMaterial({glslVersion:THREE.GLSL3,depthTest:false,depthWrite:false,vertexShader:FSQ_V,uniforms:{S:{value:new THREE.Vector2(sx,sy)},px:{value:new THREE.Vector2(1/w,1/h)}},fragmentShader:`precision highp float;in vec2 uv0;out vec4 o;uniform vec2 S,px;${NOISE}
struct Mat{vec3 c;float r,m,h,ao;};
${code}
void main(){${mode?`Mat a=mat(uv0),b=mat(fract(uv0+vec2(px.x,0))),c=mat(fract(uv0+vec2(0,px.y)));vec2 d=vec2(b.h-a.h,c.h-a.h)/(S*px);vec3 n=normalize(vec3(-d,1.));o=vec4(n.xy*.5+.5,a.m,a.ao);`:`Mat a=mat(uv0);o=vec4(sqrt(max(a.c,0.)),a.r);`}}`})
    pass(renderer,m,rt);m.dispose();return rt.texture
  }
  const out={A:run(0),B:run(1),size:[sx,sy]};renderer.setRenderTarget(null);return out
}
export const WALNUT=`Mat mat(vec2 u){vec2 p=u*vec2(2.,6.);float w=tf(p,vec2(2,6)),w2=tf(u*vec2(3.,18.)+7.,vec2(3,18));
 float ring=sin((u.y*9.+w*3.4+w2*.5)*TAU);ring=.5+.5*ring;ring=pow(ring,1.6);
 float fine=tn(u*vec2(14.,620.),vec2(14,620)),pore=smoothstep(.74,.9,tn(u*vec2(40.,900.)+3.,vec2(40,900)));
 float fig=tf(u*vec2(22.,5.)+w*1.5,vec2(22,5));
 vec3 c=mix(vec3(.42,.205,.082),vec3(.135,.052,.022),ring*.75+w2*.25);c*=.75+.5*fig;c*=.86+.28*fine;c=mix(c,vec3(.045,.018,.01),pore*.55);
 return Mat(c,.2+.1*pore+.06*w,0.,-pore*.00006,1.);}`
// Satinwood flowers set in walnut. One panel per tile.
export const MARQ=`
float petal(vec2 p,float l,float w){p.x/=l;p.y/=w;float t=sat(p.x);float b=pow(sin(PI*pow(t,.75)),.8);return (abs(p.y)-b)*w*step(0.,p.x)+step(p.x,0.)*length(p*vec2(l,w))+step(1.,p.x)*(p.x-1.)*l;}
Mat mat(vec2 u){vec2 p=(u-.5)*S;vec2 q=vec2(abs(p.x),p.y);float w=tf(u*vec2(3.,24.),vec2(3,24)),g=tn(u*vec2(16.,380.),vec2(16,380));
 vec3 ground=mix(vec3(.2,.085,.035),vec3(.085,.032,.015),sat(w*1.5-.2+.4*sin((u.x*5.+w*3.)*TAU)));vec3 c=ground*(.8+.4*g);float met=0.,hh=0.;
 vec3 sat1=vec3(.60,.35,.12),ivory=vec3(.74,.57,.33),rose=vec3(.46,.13,.06),green=vec3(.14,.17,.065),gold=vec3(1.,.72,.32);
 // stems
 float sc=S.y;vec2 a=q/sc;float st=1e3;
 {float y=a.y+.36;float x=.035+.16*sin(y*3.6)*y*1.3;st=min(st,max(abs(a.x-x)-.0055,max(-y,y-.62)));float x2=.015+.3*y*y*2.4;st=min(st,max(abs(a.x-x2)-.0045,max(-y,y-.36)));st=min(st,max(abs(a.x)-.006,max(-y,y-.5)));}
 c=mix(c,sat1*.8,smoothstep(.002,-.002,st));
 // leaves
 for(int i=0;i<7;i++){float t=float(i)/6.;float y=.04+t*.5;vec2 b=vec2(.035+.16*sin(y*3.6)*y*1.3,y-.36);float an=(i%2==0)?-.45-t*.5:2.6-t*.3;vec2 r=rot(an)*(a-b);float d=petal(r,.13-.03*t,.026);vec3 lc=mix(green,sat1*.65,h11(float(i)+2.));lc*=.70+.5*smoothstep(-.003,.003,r.y);lc*=.82+.3*smoothstep(-.4,.5,sin((r.x-abs(r.y)*1.2)*420.));lc*=mix(.3,1.,smoothstep(0.,.003,-d));c=mix(c,lc*(.8+.4*g),smoothstep(.0018,-.0018,d));}
 // flowers. Veneer petals, scorched at the base the way sand-shaded inlay is.
 for(int k=0;k<5;k++){vec2 b=k==0?vec2(0.,.155):k==1?vec2(.175,.235):k==2?vec2(.235,.02):k==3?vec2(.075,.335):vec2(.17,-.17);float R=k==0?.125:k==1?.088:k==2?.07:k==3?.052:.04;vec2 r=(k==0?vec2(p.x/sc,a.y):a)-b;float an=atan(r.y,r.x)+float(k)*.4,l=length(r);
  for(int L=0;L<5;L++){float n=L==0?13.:L==1?11.:L==2?9.:L==3?7.:5.;float rr=R*(1.-.185*float(L));float ph=an+float(L)*.37;float w1=TAU/n;float id=floor(ph/w1);float cell=mod(ph,w1)-w1*.5;float cw=abs(cell)/(w1*.5);float e=rr*(.70+.30*sqrt(max(1.-cw*cw,0.)))*(1.-.10*smoothstep(.16,0.,cw));
   float t=h11(id*3.1+float(k*17+L*5));vec3 pc=mix(vec3(.50,.27,.10),vec3(.66,.47,.24),t);if(L==0)pc=mix(vec3(.30,.11,.045),vec3(.44,.2,.08),t);if(L>2)pc=mix(vec3(.60,.42,.21),vec3(.70,.55,.33),t);
   float u0=sat((l-rr*.28)/(e-rr*.28));pc*=mix(.22,1.06,pow(u0,.75));float gr=tn(vec2(cell*60.+id*9.,l*70.),vec2(512.));pc*=.80+.36*gr;pc*=1.-.22*smoothstep(.25,.0,cw)*(1.-u0*.5);
   float ol=min((1.-cw)*w1*.5*l,max(e-l,0.));pc*=mix(.20,1.,smoothstep(.0004,.0022,ol));c=mix(c,pc,smoothstep(.0012,-.0012,l-e));met*=1.-smoothstep(.001,-.001,l-e);}
  float d0=l-R*.15;vec2 dq=rot(.785)*r/(R*.05);float dots=smoothstep(.5,.3,length(fract(dq)-.5));c=mix(c,mix(vec3(.12,.05,.02),gold*.75,dots),smoothstep(.001,-.001,d0));met=mix(met,dots,smoothstep(.001,-.001,d0));}
 // brass stringing
 float bd=sbox(p,S*.5-.028);float li=min(abs(bd)-.0022,abs(bd+.014)-.0009);li=min(li,max(abs(length(q-(S*.5-.028))-.06)-.0016,bd));float m=smoothstep(.0007,-.0007,li);c=mix(c,gold,m);met=max(met,m);hh+=m*.0003;
 return Mat(c,mix(.17,.24,met),met,hh,1.);}`
export const CARPET=`
float leafc(vec2 p,float l,float w){float t=sat(p.x/l);return max(abs(p.y)-w*sin(PI*t),max(-p.x,p.x-l));}
Mat mat(vec2 u){vec2 m=(u-.5)*S;vec2 w0=vec2(tf(u*vec2(6.),vec2(6)),tf(u*vec2(6.)+4.,vec2(6)))-.5;vec2 p=m+w0*.004;
 vec3 base=vec3(.115,.012,.016),dark=vec3(.028,.007,.014),gold=vec3(.52,.3,.085),cream=vec3(.62,.46,.27),green=vec3(.022,.075,.05);
 float hw=S.y*.5,e=hw-abs(p.y);vec3 c=base;
 vec2 q=vec2(abs(p.x),abs(p.y));
 // field lattice of small flowers
 {vec2 g=p*rot(.785)/.105;vec2 id=floor(g),f=fract(g)-.5;float a=atan(f.y,f.x),l=length(f);c=mix(c,dark,smoothstep(.06,.02,min(.5-abs(f.x),.5-abs(f.y)))*.8);c=mix(c,gold*.5,smoothstep(.02,-.02,l-.17*(.6+.4*cos(a*4.))));c=mix(c,base*1.6,smoothstep(.02,-.02,l-.05));}
 // medallion
 float an=atan(p.y,p.x),l=length(p);float R=.36+.028*cos(an*12.)+.015*cos(an*24.);float ed=.004;
 c=mix(c,gold,smoothstep(ed,-ed,l-R));c=mix(c,dark,smoothstep(ed,-ed,l-R+.012));c=mix(c,green,smoothstep(ed,-ed,l-R+.03));
 for(int k=0;k<3;k++){float n=k==0?12.:k==1?8.:8.;float rr=k==0?.3:k==1?.2:.105;float cell=mod(an+(k==1?PI/8.:0.),TAU/n)-PI/n;vec2 f=vec2(cos(cell),sin(cell))*l;float d=leafc(f-vec2(rr*.36,0.),rr*.66,rr*(k==0?.15:.25));vec3 pc=k==0?gold:k==1?cream:base*1.9;c=mix(c,dark,smoothstep(ed,-ed,d-.006));c=mix(c,pc*(.7+.5*smoothstep(0.,rr,l)),smoothstep(ed,-ed,d));c=mix(c,base,smoothstep(ed,-ed,leafc(f-vec2(rr*.5,0.),rr*.3,rr*.06)));}
 c=mix(c,gold,smoothstep(ed,-ed,l-.036));c=mix(c,dark,smoothstep(ed,-ed,l-.022));
 // corner scrolls
 {vec2 r=vec2(S.x*.5-q.x,hw-.13-q.y);float l2=length(r),a2=atan(r.y,r.x);float d=abs(l2-.12-.02*sin(a2*8.))-.006;c=mix(c,gold,smoothstep(ed,-ed,d));float cell=mod(a2,PI/8.)-PI/16.;vec2 f=vec2(cos(cell),sin(cell))*l2;c=mix(c,cream,smoothstep(ed,-ed,leafc(f-vec2(.035,0),.07,.011)));}
 // border
 float B=.118;if(e<B){c=green*.9;float x=p.x;float vine=e-.06-.022*sin(x/S.x*TAU*5.);c=mix(c,gold,smoothstep(ed,-ed,abs(vine)-.0035));float n=10.;float cx=(fract(x/S.x*n)-.5)*S.x/n;float sgn=mod(floor(x/S.x*n),2.)*2.-1.;vec2 f=vec2(cx,e-.06-sgn*.004);float a3=atan(f.y,f.x);c=mix(c,mix(cream,base*2.4,step(0.,sgn)),smoothstep(ed,-ed,length(f)-.021*(.7+.3*cos(a3*6.))));c=mix(c,gold,smoothstep(ed,-ed,length(f)-.006));}
 c=mix(c,gold,smoothstep(ed,-ed,abs(e-B)-.005));c=mix(c,gold*.9,smoothstep(ed,-ed,abs(e-.012)-.006));c=mix(c,dark,smoothstep(ed,-ed,abs(e-B-.012)-.003));
 vec2 k=u*S*420.;float tuft=.5+.5*sin(k.x*TAU*.5)*sin(k.y*TAU*.5);float n=tn(u*260.,vec2(260));float wear=tf(u*4.,vec2(4));c*=.62+.5*n+.2*tuft;c*=.82+.36*wear;
 return Mat(c,.93,0.,(tuft*.5+n)*.0011,.7+.3*tuft);}`
export const VELVET=`Mat mat(vec2 u){float n=tn(u*300.,vec2(300)),f=tf(u*7.,vec2(7)),s=tf(u*vec2(4.,40.),vec2(4,40));return Mat(vec3(.72+.42*f*(.6+.8*s))*(.8+.4*n),.86,0.,n*.00035+f*.0016,.9+.1*n);}`
export const DAMASK=`Mat mat(vec2 u){vec2 g=u*2.;g.x+=.5*step(1.,mod(g.y,2.));vec2 f=fract(g)-.5;float a=atan(f.y,f.x),l=length(f*vec2(1.25,.95));float d=l-.3*(.62+.38*cos(a*4.))-.04*cos(a*12.);float pat=smoothstep(.015,-.015,d);pat=max(pat,smoothstep(.015,-.015,abs(l-.44)-.018));pat*=1.-smoothstep(.015,-.015,l-.07);
 vec2 k=u*S*900.;float w=.5+.5*mix(sin(k.x*TAU),sin(k.y*TAU),pat);float cr=tf(u*5.,vec2(5));return Mat(vec3(.86,.81,.72)*(.93+.07*pat)*(.96+.06*cr),mix(.78,.5,pat),0.,pat*.00012+cr*.004,1.);}`
// Night sky in gold leaf on blue lacquer. A chart of invented constellations.
export const CEILING=`
float star(vec2 p,float r,float n){float a=atan(p.x,p.y);float c=mod(a+PI/n,TAU/n)-PI/n;float l=length(p);vec2 q=vec2(cos(c),abs(sin(c)))*l;float ri=r*.36;vec2 A=vec2(r,0.),B=vec2(cos(PI/n),sin(PI/n))*ri;vec2 e=B-A,w=q-A;return (e.x*w.y-e.y*w.x)/length(e)*-1.;}
Mat mat(vec2 u){vec2 p=(u-.5)*S;float cl=tf(u*4.,vec2(4));vec3 blue=mix(vec3(.004,.012,.04),vec3(.008,.026,.075),cl);vec3 c=blue;float gold=0.;
 float W=S.x/6.;
 // scattered stars
 for(int k=0;k<3;k++){float cs=S.x/(k==0?18.:k==1?40.:84.);vec2 g=p/cs;vec2 id=floor(g);for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++){vec2 c0=id+vec2(i,j);vec2 wid=mod(c0+500.*vec2(S.x/cs,ceil(S.y/cs)),vec2(S.x/cs,ceil(S.y/cs)+9.));vec2 r=h22(wid+float(k)*17.3);if(r.x>(k==0?.55:.62))continue;vec2 q=(g-c0-.2-.6*h22(wid+3.1))*cs;float R=(k==0?.027:k==1?.0105:.0034)*(.6+.8*r.y);float d=k==2?length(q)-R*.6:star(rot(r.y*.6)*q,R,k==0?8.:6.);gold=max(gold,smoothstep(.0009,-.0009,d));}}
 // constellation figures, joined by fine lines
 for(int b=0;b<6;b++)for(int s=0;s<2;s++){vec2 o=vec2((float(b)+.5)*W-S.x*.5,(s==0?-1.:1.)*S.y*.235);vec2 q=p-o;vec2 last=vec2(0);for(int i=0;i<8;i++){vec2 r=h22(vec2(float(b*2+s)*7.13+1.7,float(i)*3.71+.6));vec2 n=vec2((float(i)/7.-.5)*W*.84,(r.y-.5)*S.y*.3+.07*sin(float(i)*1.7+float(b)));if(i==6)n=vec2(last.x-.17,last.y+.17*(r.y>.5?1.:-1.));if(i>0){float d=seg(q,last,n);float L=length(n-last);float al=min(length(q-last),length(q-n));gold=max(gold,smoothstep(.0012,.0002,d)*smoothstep(.03,.034,al)*.9);}gold=max(gold,smoothstep(.0009,-.0009,star(q-n,.026+.02*r.x,8.)));gold=max(gold,smoothstep(.0012,.0002,abs(length(q-n)-.033-.01*r.x)));last=n;}}
 // centre ecliptic band with degree marks
 {float y=abs(p.y);gold=max(gold,smoothstep(.0015,-.0005,abs(y-.2)-.002));gold=max(gold,smoothstep(.0015,-.0005,abs(y-.25)-.001));float t=abs(fract(p.x/S.x*144.)-.5)*S.x/144.;float big=step(.5,1.-mod(floor(p.x/S.x*144.),6.));gold=max(gold,smoothstep(.0016,.0002,t)*step(.205,y)*step(y,mix(.225,.247,big)));}
 // painted milky way
 float mw=exp(-pow((p.y+.35*sin(p.x/S.x*TAU)-.0)/.42,2.));float mn=tf(u*vec2(9.,9.)+2.,vec2(9));c+=vec3(.012,.03,.07)*mw*smoothstep(.35,.8,mn)*1.6;
 float leaf=.75+.5*tf(u*90.,vec2(90));c=mix(c,vec3(1.,.69,.29)*leaf,gold);
 return Mat(c,mix(.2,.27,gold)+.05*cl,gold,gold*.0005+tf(u*12.,vec2(12))*.0025,1.);}`
export const METAL=`Mat mat(vec2 u){float s=tn(u*vec2(4.,500.),vec2(4,500)),f=tf(u*6.,vec2(6)),d=tf(u*34.+9.,vec2(34));return Mat(vec3(.88+.12*f),.8+.35*f+.25*s*s,1.,s*.000016+d*.00008,1.);}`
export const LACE=`Mat mat(vec2 u){float n=tn(u*vec2(260.,260.),vec2(260)),v=.5+.5*sin(u.x*TAU*90.),k=.5+.5*sin(u.y*TAU*70.);return Mat(vec3(.9+.1*v*k)*(.9+.2*n),.9,0.,(v+k)*.0002,1.);}`
