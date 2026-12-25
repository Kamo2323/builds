import * as T from "three";
import { RoundedBoxGeometry } from "three/addons/geometries/RoundedBoxGeometry.js";
const W = +(new URLSearchParams(location.search).get("w") || 1280),
  H = (W * 9) / 16;
const R = new T.WebGLRenderer({
  preserveDrawingBuffer: true,
  powerPreference: "high-performance",
});
R.setSize(W, H);
document.body.appendChild(R.domElement);
let gl = R.getContext();
console.log(
  gl.getParameter(
    gl.getExtension("WEBGL_debug_renderer_info").UNMASKED_RENDERER_WEBGL,
  ),
);
const scene = new T.Scene(),
  cam = new T.PerspectiveCamera(54, 16 / 9, 0.035, 900);
const pi = Math.PI,
  tau = 2 * pi,
  { sin, cos, sqrt, exp, pow, abs } = Math,
  V = (...a) => new T.Vector3(...a),
  C = (c) => new T.Color(c),
  Y = V(0, 1, 0);
let seed = 541;
function rand(a = 0, b = 1) {
  seed = (Math.imul(1664525, seed) + 1013904223) >>> 0;
  return a + ((b - a) * seed) / 4294967296;
}
const pick = (a) => a[Math.floor(rand(0, a.length))],
  clamp = (x) => Math.max(0, Math.min(1, x)),
  sm = (x) => clamp(x) ** 2 * (3 - 2 * clamp(x)),
  mix = (a, b, x) => a + (b - a) * x;
const keys = [
  // seconds, x, y, z, yaw, pitch, roll, vertical field
  [0, 5.25, -0.13, 50, -4.65, 6.1, 1.5, 28],
  [2, 4.12, -0.39, 36.5, -6, 7, 1, 34],
  [3.6, 3.13, -0.64, 23.8, -9.6, 11, -2, 49],
  [4.5, 2.85, -0.56, 14, -13, 13, -5, 69],
  [5.5, 3.36, 0.63, 4, -14, 8, -2, 67],
  [6.4, 3.7, 1.58, -0.65, -27, 1, 4, 65],
  [7, 3.13, 1.59, -2.36, -56, -2, 6, 70],
  [7.5, 2.2, 1.52, -3, -60, -5, 4, 76],
  [8.25, 0.48, 1.44, -3.85, -25, -6, -2, 70],
  [9.2, -0.27, 1.46, -5.95, 13, -7, -1, 65],
  [10.9, 0.275, 1.54, -10.25, -14, -8, 2, 61],
  [12.6, -0.08, 1.59, -14.5, 3, -4, 0, 62],
  [14, 0, 1.42, -17.65, 0, -2, 0, 66],
  [15, 0, 1.36, -20, 0, 0, 0, 68],
  [16.4, 0.22, 1.36, -23.45, -13, 8, -5, 65],
  [18, -0.21, 0.87, -27.9, -8, 5, 1, 68],
  [19.9, 0.28, 1.16, -33.1, 14, 13, 6, 68],
  [21.4, -0.14, 1.59, -37.25, 2, -3, -2, 66],
  [22.5, 0, 1.35, -40, 0, 0, 0, 69],
  [23.75, -0.19, 1.26, -43.1, 5, 13, 4, 71],
  [25, 0.14, 1.04, -46.55, 19, 29, 5, 72],
  [26.5, 0.04, 0.94, -50.7, 1, 56, -3, 76],
  [27.5, -0.21, 1, -53.5, -32, 41, -5, 74],
  [29, 0, 1.37, -57.55, -1, 0, 0, 69],
  [30, 0, 1.31, -60, 0, 1, 0, 67],
  [30.8, -0.1, 1.53, -62, 0, 22, -4, 70],
  [31.8, -0.65, 3.25, -64.7, 12, 53, -8, 83],
  [33.1, 0.38, 8.35, -68.5, 7, 23, -7, 79],
  [33.9, 0.85, 10.15, -70.6, -7, -9, 2, 76],
  [34.8, -0.07, 8.45, -73, -12, -54, 10, 81],
  [36, -0.5, 3.12, -76.3, 9, -36, 8, 73],
  [36.9, 0, 1.52, -78.6, 0, -6, 0, 68],
  [37.5, 0, 1.36, -80, 0, 0, 0, 68],
  [38.6, -0.55, 1.78, -82.8, 5, 6, -4, 66],
  [39.8, -2.66, 1.93, -86.43, 36, 7, -4, 69],
  [41, -4.05, 2.85, -90.1, 92, 0, -3, 73],
  [42.2, -2.23, 2.27, -93.91, 151, 3, 4, 69],
  [43.6, 0.16, 1.49, -96.8, 182, 7, 2, 61],
  [45, 0, 1.39, -100, 180, 4, 0, 63],
  [46.4, 0.29, 2.05, -104.2, 182, -4, -3, 61],
  [48, 5.8, 5.65, -111, 194, -12, -6, 57],
  [50, 22, 10, -122, 207, -12, -4, 52],
  [53, 63, 13, -126, 220, -8, -1, 46],
  [55.95, 102, 13, -112, 237, -5, 0, 41],
  [57.5, 114, 12, -105, 242, -4, 0, 40],
];
function pose(t) {
  let i = 0;
  while (i < keys.length - 2 && keys[i + 1][0] < t) i++;
  let a = keys[i],
    b = keys[i + 1],
    p = keys[i - 1] || a,
    q = keys[i + 2] || b,
    h = b[0] - a[0],
    x = clamp((t - a[0]) / h);
  let [, X, y, z, yaw, pitch, roll, f] = a.map(
    (v, k) =>
      mix(v, b[k], sm(x)) +
      x *
        (1 - x) *
        h *
        (((1 - x) * (b[k] - p[k])) / (b[0] - p[0]) -
          (x * (q[k] - v)) / (q[0] - a[0])),
  );
  let impulse = exp(-((t - 4.58) ** 2) / 0.26);
  cam.position.set(
    X + 0.012 * impulse * sin(t * 53),
    y + 0.018 * impulse * cos(t * 48),
    z,
  );
  roll += 0.19 * impulse * sin(t * 43);
  cam.rotation.set(
    (pitch * pi) / 180,
    (-yaw * pi) / 180,
    (roll * pi) / 180,
    "YXZ",
  );
  cam.fov = f * (1 - 0.13 * sm((t - 5) / 2.5) * (1 - sm((t - 44) / 3)));
  cam.updateProjectionMatrix();
}
const time = { value: 0 },
  wide = { value: 0 },
  moon = { value: V() },
  actions = [],
  regions = [];
function region(idx, parent = scene) {
  let g = new T.Group();
  g.idx = idx;
  g.batches = new Map();
  parent.add(g);
  regions.push(g);
  return g;
}
let ext = region(0),
  train = region(0),
  bridge = region(0),
  dine = region(1),
  wild = region(2),
  sea = region(3),
  lib = region(4),
  obs = region(5),
  G = ext;
const grain = `
float hash(vec2 p){vec3 a=fract(vec3(p.xyx)*.1031);a+=dot(a,a.yzx+33.33);return fract((a.x+a.y)*a.z);}
float noise(vec2 p){vec2 i=floor(p),u=fract(p);u=u*u*(3.-2.*u);return mix(mix(hash(i),hash(i+vec2(1,0)),u.x),mix(hash(i+vec2(0,1)),hash(i+vec2(1,1)),u.x),u.y);}
float fb(vec2 p){return noise(p)*.54+noise(p*2.15+5.)*.26+noise(p*4.32)*.13+noise(p*9.1)*.07;}`;
function shader(v, f, uni = {}, extra = {}) {
  return new T.ShaderMaterial({
    vertexShader: v,
    fragmentShader: f,
    uniforms: { t: time, wide, moon, ...uni },
    ...extra,
  });
}
const vs = `
varying vec3 P,N,A;varying vec3 local;varying vec2 tex;
void main(){
local=position;tex=uv;vec4 p=vec4(position,1.);vec3 n=normal;A=vec3(1);
#ifdef USE_INSTANCING
p=instanceMatrix*p;mat3 M=mat3(instanceMatrix);
n=M*(n/vec3(dot(M[0],M[0]),dot(M[1],M[1]),dot(M[2],M[2])));
#endif
#ifdef USE_INSTANCING_COLOR
A=instanceColor;
#endif
P=(modelMatrix*p).xyz;N=normalize(mat3(modelMatrix)*n);
gl_Position=projectionMatrix*viewMatrix*vec4(P,1.);}`;
const fs = `
varying vec3 P,N,A;varying vec3 local;varying vec2 tex;
uniform float t,zone,kind,wide;
uniform vec3 moon,base;
${grain}
vec3 n,v,al;
float metal,rough;
float sat(float v){return clamp(v,0.,1.);}
vec3 lit(vec3 l,vec3 c,float fall){
 float d=dot(l,l);l*=inversesqrt(d+.0001);
 vec3 h=normalize(l+v);float a=sat(dot(n,l)),b=sat(dot(n,h)),e=sat(dot(l,h));
 float r=rough+.035*fall/(d+.03);r*=r;
 float D=r/pow(1.+(r-1.)*b*b,2.);
 vec3 F=mix(vec3(.045),al,metal);F+=(1.-F)*pow(1.-e,5.);
 float G=1./(4.*mix(.23,1.,sat(dot(n,v)))*(.35+.65*a));
 return c*((.019+.98*a)*al*(1.-metal*.65)+G*D*F*a)/(fall+d);}
float bell(float x,float w){return exp(-x*x*w);}
void main(){
 n=normalize(N)*(gl_FrontFacing?1.:-1.);v=normalize(cameraPosition-P);float d=distance(P,cameraPosition);
 float x=abs(P.x),z=P.z,y=P.y;
 vec3 Q=P;
 if(zone==0.&&y< -1.32&&x<4.)Q.z+=mod(11.*t,20.);
 vec2 uv=vec2(Q.z+Q.x*.79,Q.y+Q.x*.33);
 float fine=noise(uv*144.),grainy=fb(uv*6.),r=noise(uv*36.)-.5;
 float rim=pow(1.-abs(dot(n,v)),3.);
 al=A*base*(.71+.52*grainy+.21*r+.16*(fine-.5));
 metal=kind==1.?.91:0.;
 rough=kind==1.?.096+.15*grainy+.048*r:kind==2.?.29:.56;
 if(kind==2.){
 vec2 st=vec2(Q.z+Q.x,Q.y+.082*Q.x);
 float b=fb(st*vec2(1.3,15.));float a=sin(167.*st.y+19.*b);
 al*=.42+.74*b+.135*a+.18*fine;}
 if(kind==3.){
 vec2 b=vec2(Q.z+Q.x,Q.y*2.);b.x+=.5*mod(floor(b.y),2.);vec2 e=abs(fract(b)-.5);
 al*=(.24+.85*hash(floor(b)))*(1.-.65*smoothstep(.419,.489,max(e.x,e.y)))+r*.26;
 al*=.58+.58*fb(Q.zy*vec2(2.,.4));rough=.77;}
 vec3 c=vec3(0),fog=vec3(.01);float den=.033;
 vec3 gold=vec3(1.,.51,.196),ice=vec3(.31,.655,1.);
 vec3 ref=reflect(-v,n);
 float h=ref.y+.018*r+.012*(fine-.5);
 float strip=bell(h-.19,196.)*.98+bell(h+.04,1400.)*.63+bell(h+.51,340.)*.21;
 vec3 reflection=ice*(.006+.14*smoothstep(.13,.96,h)+strip*.76);
 if(zone==0.){
 float a=max(0.,dot(n,normalize(vec3(-.72,.64,-.25))));
 c=al*(vec3(.011,.026,.057)+vec3(.252,.49,.665)*a+vec3(.024,.068,.142)*max(0.,n.y));
 c+=rim*(.006+.19*a)*ice*(kind==1.?2.:.33);
 c+=lit(vec3(0,1.31,15.34)-P,vec3(1.,.67,.32)*1.12,.41);
 c+=lit(vec3(2.,4.,-1.),ice*1.52,1.);
 if(z<0.&&z>-101.&&x<5.){
  vec3 l=z> -20.?gold:z> -40.?vec3(.19,1.,.51):z> -60.?vec3(.035,.61,1.):z> -80.?vec3(1.,.21,.055):vec3(.58,.21,1.);
  c+=lit(vec3(sign(P.x)*2.65,1.48,z)-P,l*.34,.27);
  reflection+=l*bell(h-.31,30.)*1.26;}
 if(y< -1.26&&x<3.16){
 c*=.19+.81*smoothstep(1.09,2.77,x+max(0.,max(z-14.,-100.-z)));
 float k=bell(x-.95,7.)+.45*bell(x-3.,38.);
 c*=.89+grainy*.24-.57*k;
 if(z>15.)c+=gold*.196*bell(x,.39)*exp(-(z-15.)*.16)*(.56+r);
 c+=vec3(.18,.36,.51)*pow(fine,15.)*.24;}
 
 if(kind==3.&&y< -2.52){c*=.6+.29*smoothstep(3.,9.,-y);
 float f=abs(mod(Q.z,20.)-10.);
 c+=vec3(1.,.32,.075)*bell(f-1.6,.41)*bell(y+5.25,.182)*.104;}
 if(x<1.96&&z>0.&&z<14.1){c+=lit(vec3(2.84-x,3.-y,-.9),ice*1.45,1.5);
 c+=lit(vec3(1.92-x,.36-y,2.25-z),gold*1.61,.3);
 reflection+=gold*bell(h-.36,80.)*(.06+.75*bell(z-4.,.25));}
 den=mix(.0058,.00285,wide);fog=mix(vec3(.009,.044,.089),vec3(.031,.109,.19),smoothstep(80.,290.,d));
 if(y< -6.)den+=.000125*min(36.,-y);}
 if(zone==1.){
 if(y<.09&&x<.58)al*=.82+.31*cos(3.14*z);
 if(abs(y-.847)<.029){
 vec2 b=vec2(x-1.214,abs(mod(z,2.)-1.)-.245);
 al*=1.-.73*bell(length(b),26.);
 al*=1.-.84*bell(x-.892,110.)*bell(mod(z,2.)-1.,81.);}
 if(y<.08)al*=2.89;
 float dz=mod(z,2.)-1.;
 vec3 nearL=vec3(1.77*sign(P.x)-P.x,1.33-y,-dz);
 float pool=smoothstep(.04,.67,y)*(.26+.74*bell(dz,2.6));
 c=al*vec3(.051,.022,.021);
 c+=lit(nearL,vec3(1.,.52,.213)*.68,.064)*(.24+.76*pool);
 c+=lit(vec3(-P.x,2.53-y,-dz),vec3(1,.57,.235)*1.12,.38)*(.19+.81*bell(x,.72));
 c+=lit(vec3(sign(P.x)*2.7-P.x,1.99-y,.41-dz),vec3(.19,.57,1.)*1.08,.94)*smoothstep(.72,1.72,y);
 c*=.48+.52*smoothstep(.02,.84,y);
 c+=smoothstep(.76,.97,y)*(1.-smoothstep(1.19,1.41,y))*(1.-smoothstep(.91,1.29,x))*lit(vec3(-P.x,1.1,.38),vec3(1.,.73,.51)*.73,.21);
 c*=.39+.61*max(smoothstep(.2,.48,y),1.-smoothstep(.76,1.,x));
 c+=al*gold*bell(y-.837,26.)*bell(x-1.24,2.04)*bell(dz,5.)*.32;
 c*=.68+.32*smoothstep(.03,.55,abs(dz)+.26);
 reflection=gold*(.038+strip*.87+bell(h-.56,84.)*.66)+ice*.35*bell(h+.33,110.);
 fog=vec3(.065,.024,.012);den=.026;}
 if(zone==2.){
 if(kind==2.6){
 float u=abs(tex.x-.5);float q=tex.y*17.-sqrt(u+.03)*3.42;
 float w=pow(.5+.5*cos(q*6.28),16.);
 al*=.34+.87*fb(tex*8.)+.13*w+.56*bell(u,1200.);
 n=normalize(n+vec3(.048*sin(q*6.28),.018*r,.025*sin(u*280.)));
 rough=.29;}
 float f=fb(P.xz*.78+P.y*.25+t*.11);
 c=al*vec3(.011,.043,.039);
 c+=lit(vec3(1.7-P.x,4.-y,2.),vec3(.44,.94,.83)*(.1+f*f*11.),2.);
 c+=lit(vec3(sign(P.x)*1.12-P.x,.51-y,mod(-z+1.,2.)-1.),vec3(.06,.72,.81)*.52,.18);
 c+=lit(vec3(-P.x,2.-y,mod(-z+2.,4.)-2.),gold*.82,.28);
 c+=rim*.032*vec3(.17,1.,.73);c*=.44+.56*smoothstep(.05,1.33,y);
 c*=.67+.33*sin(P.z*1.48+P.x*.94+1.);
 if(kind==2.6)c+=al*vec3(.26,.64,.26)*pow(sat(dot(normalize(vec3(.4,.82,-.4)),-v)),3.)+vec3(.004,.024,.015)*grainy;
 if(kind==2.5){
 float q=length(local.xz);
 float stripes=sin(tex.x*276.46+q*2.+r*.32);
 float f=fb(local.xz*4.6);
 float spores=smoothstep(.72,.79,noise(local.xz*16.));
 float stem=1.-smoothstep(.0,.32,q);
 float g=pow(sat(1.-local.y*.95),3.)*(.25+.75*q*q);
 c=al*(.092+.18*f+.71*g+.37*spores+.19*stripes*g);
 c+=vec3(.6,.95,.93)*pow(q,7.)*(.14+.24*spores);
 if(n.y<-.01)c=(al+.15)*(.66+stripes*.26+stem);
 }
 if(kind==2.4)c+=vec3(.23,.71,.56)*pow(tex.y,3.);
 c+=vec3(.022,.102,.064)*bell(x-1.11,4.)*bell(y-.61,8.)*(.56+.44*sin(9.*z));
 float shaft=fb(vec2(z+y*.8+x*.4,0.)*1.86);
 c+=vec3(.189,.29,.164)*pow(shaft,5.)*smoothstep(.05,1.,y)*smoothstep(1.,7.,d);
 den=.083;fog=vec3(.004,.053,.047);}
 if(zone==3.){
 float q=fb(P.xz*1.26+P.y*.35+t*.32);
 float a=.12+2.6*pow(max(0.,1.-abs(q-.51)*8.),3.);
 c=al*(vec3(.007,.054,.096)+max(0.,n.y+.2)*vec3(.039,.44,.74)*a)+ice*rim*.041;
 c+=lit(vec3(sign(P.x)*1.65-P.x,.26-y,0.),vec3(.012,.43,.75)*.256,.19);
 reflection*=.24;
 if(kind==2.77)c=vec3(.0005,.016,.028)+rim*ice*.008;
 if(kind==2.81)c+=al*.17;
 if(y<.09&&x<2.1){
 float spot=bell(P.x+.28,2.1)*pow(fb(uv*2.5+t*.34),3.);
 c+=vec3(.022,.38,.51)*(a*.123+spot*1.54)*(.6+rim);
 c+=vec3(.075,.42,.49)*bell(abs(x-1.68),38.)*.23;
 }
 
 den=.082;fog=vec3(.001,.032,.073);}
 if(zone==4.){
 if(kind==2.91){
 vec2 st=tex;
 float line=step(.51,fract(st.y*23.))*step(.15,st.x)*step(st.x,.88)*step(.123,st.y)*step(st.y,.86);
 al*=1.-.77*line*step(.19,noise(floor(st*vec2(49.,23.))));}
 
 float dz=mod(-z+1.25,2.5)-1.25;
 c=al*vec3(.056,.026,.029);
 c+=lit(vec3(sign(P.x)*2.23-P.x,mod(-y+2.25,3.)-1.5,dz),vec3(1.,.416,.143)*1.73,.34);
 c+=lit(vec3(-P.x,3.,dz),vec3(.24,.51,1.)*3.1,1.);
 c+=lit(vec3(-P.x,1.-y,0.),gold*.69,.42);
 c*=.51+.43*cos(y*2.15+z*.67);
 reflection=gold*(.032+strip*.74)+ice*.32*bell(h-.55,8.);
 c+=lit(vec3(-P.x,10.4-y,-79.2-z),vec3(.18,.47,.97)*6.8,4.);
 if(kind==2.87)c+=vec3(.39,.156,.036)*(.22+pow(tex.y,3.));
 if(kind==2.91)c+=al*vec3(.75,.49,.21)*(.27+abs(n.y)*.57);
 if(y<.08)c+=al*.149;
 den=.041;fog=mix(vec3(.051,.023,.019),vec3(.024,.069,.137),smoothstep(1.,14.,y));}
 if(zone==5.){
 c=al*vec3(.069,.033,.12);
 c+=lit(vec3(0,2.32,-90)-P,vec3(1.,.55,.18)*4.44,.19);
 c+=lit(vec3(-2.-P.x,5.-y,1.),vec3(.28,.61,1.)*4.,2.);
 reflection+=gold*(strip*.836+bell(h-.66,49.)*.49);
 c+=rim*vec3(.047,.018,.1);if(y<.03)c*=.17+.28*smoothstep(1.,2.,length(vec2(x,z+90.)));den=.021;fog=vec3(.029,.013,.067);}
 if(kind==1.)c+=reflection*(al+.082+rim*.36);
 if(kind==2.)c+=reflection*.071*(rim+.43);
 if(kind>=4.)c=A*base*(kind-3.)*(.45+.55*abs(dot(n,v)));
 if(zone==0.&&kind>4.&&kind<6.&&y>.73&&y<2.49&&x>2.1&&x<2.32){
 float u=abs(mod(Q.z,2.)-1.);
 c*=.25+1.01*bell(u,2.4)*(.57+.41*sin(27.*floor(Q.z*.5))+.99*bell(y-1.42,14.));
 c*=.64+.36*smoothstep(.02,.076,abs(u-.543));
 c*=.22+.78*smoothstep(.83,1.51,y);
 c+=vec3(.35,.26,.18)*bell(y-1.26,45.)*bell(u,39.);}
 if(kind==5.65){float l=mod(z,2.)-1.;
 c=vec3(1.,.51,.196)*(.16+.93*bell(y-1.339,128.))*(.47+1.17*abs(dot(n,v)));
 c+=vec3(.79,.41,.13)*bell(y-1.292,450.);}
 if(kind==11.)c=vec3(1.,.42,.085)*(3.1+3.*bell(local.y-.059,126.))*(1.+.21*sin(z*42.+t*11.));
 if(kind==10.){
 float b=fb(uv*10.51+.29*t);
 float a=fb(uv*22.05+b*2.94+.31*t);
 float f=fb(uv*71.+a*1.67-.63*t);
 c=vec3(1.,.394,.048)*(.31+4.*pow(.45*a+.3*b+.25*f,2.1))*(1.21+rim*3.1);
 c+=vec3(2.,1.4,.51)*smoothstep(.47,.81,f*.46+a*.54);
 }
 gl_FragColor=vec4(mix(c,fog,1.-exp(-den*max(0.,d-1.6))),1.);}
`;
let materials = new Map();
function mat(zone, kind, color = 0xffffff) {
  const id = zone + "_" + kind + "_" + color;
  if (!materials.has(id))
    materials.set(
      id,
      shader(
        vs,
        fs,
        {
          zone: { value: zone },
          kind: { value: kind },
          base: { value: C(color) },
        },
        { side: T.DoubleSide },
      ),
    );
  return materials.get(id);
}
const cube = new T.BoxGeometry(),
  ball = new T.SphereGeometry(1, 18, 12),
  small = new T.SphereGeometry(1, 8, 6),
  rod = new T.CylinderGeometry(1, 1, 1, 16),
  pin = new T.CylinderGeometry(0, 1, 1, 10),
  round = new RoundedBoxGeometry(1, 1, 1, 2, 0.12),
  dummy = new T.Object3D();
function put(geo, c, k, x, y, z, w, h, d, rx = 0, ry = 0, rz = 0) {
  dummy.position.set(x, y, z);
  dummy.scale.set(w, h, d);
  if (rx?.isQuaternion) dummy.quaternion.copy(rx);
  else dummy.rotation.set(rx, ry, rz);
  dummy.updateMatrix();
  let key = geo.uuid + ":" + k,
    b = G.batches.get(key);
  if (!b) {
    b = { geo, k, ms: [], cs: [] };
    G.batches.set(key, b);
  }
  b.ms.push(dummy.matrix.clone());
  b.cs.push(C(c));
}
const box = (x, y, z, w, h, d, c, k = 0, ...a) =>
    put(cube, c, k, x, y, z, w, h, d, ...a),
  orb = (x, y, z, w, h, d, c, k = 0, ...a) =>
    put(ball, c, k, x, y, z, w, h, d, ...a),
  dot = (x, y, z, s, c, k = 0) => put(small, c, k, x, y, z, s, s, s),
  cyl = (x, y, z, w, h, c, k = 0, ...a) =>
    put(rod, c, k, x, y, z, w, h, w, ...a),
  cone = (x, y, z, w, h, c, k = 0, ...a) =>
    put(pin, c, k, x, y, z, w, h, w, ...a);
function bar(a, b, r, c, k = 0, geo = rod) {
  let p = V(...a),
    q = V(...b),
    m = p.clone().lerp(q, 0.5),
    l = p.distanceTo(q);
  put(
    geo,
    c,
    k,
    m.x,
    m.y,
    m.z,
    r,
    l,
    r,
    new T.Quaternion().setFromUnitVectors(Y, q.sub(p).normalize()),
  );
}
let rings = {};
function ring(x, y, z, s, r, c, k = 1, rx = 0, ry = 0, rz = 0, arc = tau) {
  let id = (r / s).toFixed(4) + "_" + arc;
  put(
    (rings[id] ??= new T.TorusGeometry(1, r / s, 7, 64, arc)),
    c,
    k,
    x,
    y,
    z,
    s,
    s,
    s,
    rx,
    ry,
    rz,
  );
}
function mesh(geo, material, x = 0, y = 0, z = 0) {
  let m = new T.Mesh(geo, material);
  m.position.set(x, y, z);
  G.add(m);
  return m;
}
function flush() {
  for (let g of regions) {
    for (let { geo, k, ms, cs } of g.batches.values()) {
      let m = new T.InstancedMesh(geo, mat(g.idx, k), ms.length);
      ms.forEach((v, i) => {
        m.setMatrixAt(i, v);
        m.setColorAt(i, cs[i]);
      });
      g.add(m);
    }
    g.batches.clear();
  }
}
const brass = 0xe9b864,
  iron = 0x293848,
  black = 0x141928,
  cream = 0xffdf96,
  warm = 0xffad58,
  wood = 0x90361f,
  sides = [-1, 1];
function particles(data, mode = 0) {
  let b = new T.BufferGeometry(),
    a = [],
    s = [],
    c = [];
  for (let [x, y, z, r, col, o = 1] of data) {
    a.push(x, y, z);
    s.push(r, o);
    c.push(...C(col).toArray());
  }
  for (let [name, v, l] of [
    ["position", a, 3],
    ["size", s, 2],
    ["tint", c, 3],
  ])
    b.setAttribute(name, new T.Float32BufferAttribute(v, l));
  let m = shader(
    `
 attribute vec2 size;attribute vec3 tint;uniform float t,wide;varying vec4 col;varying float id;
 void main(){vec3 p=position;id=float(gl_VertexID);float r=size.x;float o=size.y;
 #if MODE == 1
 p.y+=sin(t*1.63+id)*.19;p.x+=.23*cos(t+id*57.);p.z+=.18*sin(id+t);o*=.6+.4*sin(id+3.1*t);
 #elif MODE == 2
 p=mod(p+vec3(t*.76+smoothstep(46.,51.,t)*cameraPosition.x*.81,-t*(1.+fract(id*.312)), -t*11.+smoothstep(45.,50.,t)*(cameraPosition.z+100.+(t-45.)*11.))-cameraPosition+28.,56.)-28.+cameraPosition;
 o*=smoothstep(2.23,2.77,abs(p.x))+smoothstep(1.,4.,p.y-3.);
 #elif MODE == 3
 float age=fract(position.z+t*.124);p=vec3(position.x*(.25+age*5.2)+age*(8.-wide*23.),3.09+pow(age,.66)*(12.+wide*3.)+position.y*(age*4.3+.29)+1.2*sin(20.*age+3.*t)*age,12.8-age*89.);r*=.7+age*(7.-1.4*wide);o*=1.-smoothstep(.36,.92,age);
 #elif MODE == 7
 float age=fract(position.z+t*.709);
 p=vec3(position.x*(1.+age*.77),-.69+age*(position.y+.84)-.21*cos(12.*t+id),13.11-age*15.);
 r*=.59+age*2.8;o*=(1.-smoothstep(.15,.83,age))*(.53+.47*sin(21.*t-9.*age));
 #elif MODE == 4
 p.y=mod(p.y+t*(.24+.4*fract(id*.31)),8.);p.x+=sin(id+t*2.)*.08;
 #elif MODE == 5
 float age=fract(position.z+t*.58);p=vec3(position.x*(1.+age*4.),3.+age*(position.y+4.)-age*age*4.,12.8-age*21.);o*=1.-age;
 #endif
 vec4 mv=modelViewMatrix*vec4(p,1.);gl_Position=projectionMatrix*mv;
 float px=r*projectionMatrix[1][1]*${H / 2}.0/max(.05,-mv.z);
 gl_PointSize=clamp(px,1.,511.);col=vec4(tint,o*min(1.,px*px)*smoothstep(.06,.48,-mv.z));
 #if MODE == 2
 col.a*=1.-smoothstep(18.,28.,length(p-cameraPosition));col.a*=1.-smoothstep(9.,31.,px);
 #endif
 }`.replace(".5.0", ".5"),
    `
 varying vec4 col;varying float id;uniform float t;
 ${grain}
 void main(){vec2 p=gl_PointCoord*2.-1.;float r=length(p);if(r>1.) discard;
 float a=pow(1.-r,3.);
 #if MODE == 6
 gl_FragColor=vec4(col.rgb,col.a*pow(1.-r,1.92));return;
 #elif MODE == 3 || MODE == 7
 float f=fb(p*4.1+id+t*.36);a=smoothstep(.04,.44,1.-r+(f-.5)*.8)*(1.-smoothstep(.76,1.,r));
 gl_FragColor=vec4(col.rgb*(.099+(.46-p.y*.66)*f+max(0.,-p.y)*.34),col.a*a);return;
 #elif MODE == 4
 a=.08+smoothstep(.73,.96,r)*.6+smoothstep(.32,.0,length(p+vec2(.31,.44)));
 #elif MODE == 2
 a=(1.-smoothstep(.35,1.,r))*.82;
 #elif MODE == 1
 a=a*.34+3.5*(1.-smoothstep(.02,.135,r));
 #else
 a=a*.48+1.5*pow(1.-r,16.);
 #endif
 gl_FragColor=vec4(col.rgb*a*col.a,1.);}`,
    {},
    {
      transparent: true,
      depthWrite: false,
      blending: [3, 6, 7].includes(mode)
        ? T.NormalBlending
        : T.AdditiveBlending,
      defines: { MODE: mode },
    },
  );
  let pts = new T.Points(b, m);
  pts.frustumCulled = false;
  G.add(pts);
  return pts;
}
const array = (n, fn) => Array.from({ length: n }, (_, i) => fn(i));
const sky = mesh(
  new T.SphereGeometry(550, 48, 32),
  shader(
    `
varying vec3 dir;void main(){dir=position;gl_Position=projectionMatrix*viewMatrix*vec4(position+cameraPosition,1.);}`,
    `
varying vec3 dir;uniform vec3 moon;uniform float t,wide;
${grain}
void main(){vec3 D=normalize(dir);float h=D.y;vec2 p=D.xz/(abs(h)+.17);
 vec3 c=mix(vec3(.018,.089,.147),vec3(.0006,.002,.013),smoothstep(-.07,.42,h));
 float v=fb(p*1.5+t*.017);c+=vec3(.014,.007,.046)*v;
 float a=atan(D.z,-D.x)+1.57;
 for(int i=0;i<3;i++){float k=float(i);
 float x=a+k*2.6+t*.026;
 float b=.183+k*.079+sin(x*3.1)*.084+.032*sin(x*12.+t*.14)+.059*fb(vec2(x*8.,k+t*.11));
 float u=h-b;float w=fb(vec2(32.*x+u*5.,t*.38+k));
 float curtain=smoothstep(-.011,.036,u)*exp(-max(0.,u)*8.)*(.25+.81*w+.47*noise(vec2(x*460.+u*69.,t*.52)))*(.52+.48*sin(6.*x+k));
 c+=curtain*mix(vec3(.002,.58,.324),vec3(.064,.021,.362),smoothstep(.04,.24,u+k*.024));}
 vec2 st=(D.xz/(D.y+1.16))*440.;float spark=hash(floor(st));
 c+=step(.984,spark)*pow(max(0.,1.-length(fract(st)-.5)*2.),6.)*(.6+3.*hash(floor(st)*.7))*smoothstep(.015,.23,h);
 float radius=mix(.06,.081,wide);float d=distance(D,moon)/radius;
 c+=vec3(.156,.39,.61)*(.37*exp(-abs(d-1.)*2.5)+.37*exp(-d*.68));
 if(d<1.){float f=fb(D.xy*93.)+.35*fb(D.xy*320.);c=mix(vec3(.37,.72,.91),vec3(3.5,3.5,2.94),smoothstep(.37,.84,f));}
 gl_FragColor=vec4(c,1.);}`,
    {},
    { side: T.BackSide, depthWrite: false },
  ),
);
sky.frustumCulled = false;
sky.renderOrder = -5;
const rt = (w = W, h = H, depth = false) =>
  new T.WebGLRenderTarget(w, h, { type: T.HalfFloatType, depthBuffer: depth });
const raw = rt(W, H, true),
  acc = rt(),
  blur = array(5, (i) => [
    rt(W >> (i + 1), H >> (i + 1)),
    rt(W >> (i + 1), H >> (i + 1)),
  ]);
raw.depthTexture = new T.DepthTexture(W, H, T.UnsignedIntType);
const mirror = rt(W >> 1, H >> 1, true),
  opposite = new T.PerspectiveCamera();
let reflector;
function reflectScene() {
  opposite.copy(cam);
  opposite.position.y = -cam.position.y - 0.014;
  let forward = cam.getWorldDirection(V());
  forward.y *= -1;
  opposite.up.copy(Y).applyQuaternion(cam.quaternion);
  opposite.up.x *= -1;
  opposite.up.z *= -1;
  opposite.lookAt(opposite.position.clone().add(forward));
  reflector.visible = false;
  const sceneState = [ext, bridge, train].map((g) => g.visible);
  if (cam.position.z < -100) {
    train.visible = false;
    ext.visible = false;
    bridge.visible = false;
  }
  R.setRenderTarget(mirror);
  R.clear();
  R.render(scene, opposite);
  reflector.visible = true;
  [ext, bridge, train].forEach((g, i) => (g.visible = sceneState[i]));
}
const plane = new T.Mesh(new T.PlaneGeometry(2, 2)),
  ortho = new T.Camera();
plane.frustumCulled = false;
function fx(f, u, extra) {
  return shader(
    "varying vec2 v;void main(){v=uv;gl_Position=vec4(position,1.);}",
    "varying vec2 v;" + f,
    Object.fromEntries(Object.entries(u).map(([k, value]) => [k, { value }])),
    { depthTest: false, depthWrite: false, ...extra },
  );
}
const combine = fx(
  `uniform sampler2D img,depth;uniform float weight,t;
${grain}
float dep(vec2 p){return .035/(1.-texture2D(depth,p).x*.9999611);}
void main(){vec3 c=texture2D(img,v).rgb;float z=dep(v);float a=0.;float angle=hash(gl_FragCoord.xy+fract(t*271.1)*161.)*6.28;
 for(int i=0;i<14;i++){float f=float(i)+1.;angle+=2.4;vec2 u=vec2(.5625*cos(angle),sin(angle))*.013*f/(.45+z);
 float q=z-dep(v+u);a+=smoothstep(.003,.051,q)*(1.-smoothstep(.17,.61,q));}
 gl_FragColor=vec4(c*weight*exp(-a*.12),1.);}`,
  { img: raw.texture, depth: raw.depthTexture, weight: 1 },
  {
    transparent: true,
    blending: T.CustomBlending,
    blendSrc: T.OneFactor,
    blendDst: T.OneFactor,
  },
);
const focused = rt(),
  lens = fx(
    `
uniform sampler2D frame,depth;
uniform float focus,iris;
${grain}
float coc(vec2 uv){return clamp(iris*(1./focus-(1.-texture2D(depth,uv).r*.9999611)/.035),-.024,.01);}
void main(){
 float z=coc(v),r=abs(z);vec3 c=texture2D(frame,v).rgb;
 float rot=6.28*hash(gl_FragCoord.xy),w=1.;
 if(r>.00038){
 for(int i=0;i<52;i++){
 rot+=2.39996;float l=sqrt((float(i)+.5)/52.);
 vec2 q=v+vec2(.55*cos(rot),sin(rot))*l*r;
 float f=coc(q);
 float m=z<0.?1.:smoothstep(-.00092,.00032,f);
 vec3 a=texture2D(frame,q).rgb;
 m*=.91+.28*min(4.,dot(a,vec3(.2,.7,.1)));
 c+=m*a;w+=m;}
 }
 gl_FragColor=vec4(c/w,1.);
}`,
    { frame: acc.texture, depth: raw.depthTexture, focus: 1, iris: 0 },
  );
function optical(t) {
  let k = [
    [0, 47, 0.043],
    [2, 25, 0.041],
    [3.6, 9.3, 0.032],
    [4.32, 2.77, 0.013],
    [5.16, 2.8, 0.013],
    [6.76, 1.8, 0.014],
    [7.53, 3.8, 0.016],
    [8.65, 3, 0.013],
    [9.8, 2.08, 0.01],
    [11.3, 2.51, 0.011],
    [12.89, 4.2, 0.015],
    [14.5, 4, 0.012],
    [16.4, 2.71, 0.011],
    [18.06, 1.69, 0.008],
    [19.1, 2.4, 0.01],
    [21.5, 4.3, 0.012],
    [23.58, 5.9, 0.016],
    [25.65, 6.6, 0.024],
    [26.67, 5.1, 0.022],
    [28.51, 4.9, 0.015],
    [30.5, 5, 0.015],
    [32.6, 7.33, 0.012],
    [34, 7.63, 0.011],
    [36.3, 4, 0.014],
    [37.8, 9, 0.023],
    [41, 4, 0.009],
    [43, 5.36, 0.018],
    [45, 8, 0.014],
    [46.9, 5.36, 0.019],
    [50, 41, 0.035],
    [56, 126, 0.079],
    [58, 140, 0.08],
  ];
  let i = 1;
  while (k[i][0] < t) i++;
  let a = k[i - 1],
    b = k[i],
    u = sm((t - a[0]) / (b[0] - a[0]));
  lens.uniforms.focus.value = mix(a[1], b[1], u);
  lens.uniforms.iris.value = mix(a[2], b[2], u);
}

const bp = fx(
  `uniform sampler2D img;uniform vec2 dir;uniform float cut;
void main(){vec3 c=texture2D(img,v).rgb*.227;
for(int j=0;j<2;j++){float x=j==0?1.385:3.231;c+=(texture2D(img,v+dir*x).rgb+texture2D(img,v-dir*x).rgb)*(j==0?.316:.0703);}
gl_FragColor=vec4(max(c-cut,0.),1.);}`,
  { img: null, dir: new T.Vector2(), cut: 0 },
);
const finish = fx(
  `uniform sampler2D img,b0,b1,b2,b3,b4;uniform float fade,t,beam;uniform vec2 lamp;
${grain}
void main(){vec2 p=v-.5;float r=dot(p,p);vec2 q=v;
vec3 c=texture2D(img,q).rgb;c.r=texture2D(img,q+p*r*.0036).r;c.b=texture2D(img,q-p*r*.0036).b;
vec3 b=texture2D(b0,q).rgb*.11+texture2D(b1,q).rgb*.13+texture2D(b2,q).rgb*.14+texture2D(b3,q).rgb*.17+texture2D(b4,q).rgb*.23;
 vec3 streak=vec3(0.);
 for(int i=-7;i<=7;i++){float k=float(i);
 vec3 a=texture2D(b1,v+vec2(k*.008,0.)).rgb;
 streak+=min(a,vec3(4.))*exp(-abs(k)*.29);}
 c+=streak*vec3(.012,.017,.024);
 if(beam>.0){
 vec2 uv0=(v-lamp)*vec2(1.7778,1.);
 float l=length(uv0);
 float spoke=pow(abs(cos(atan(uv0.y,uv0.x)*5.+.16)),40.);
 c+=vec3(1.,.616,.19)*beam*(spoke*exp(-l*23.)*.38+.19*exp(-l*9.));
 c+=vec3(.62,.85,1.)*beam*exp(-abs(uv0.y)*329.-abs(uv0.x)*5.5)*.23;
 vec2 g=p+(lamp-.5)*.78;
 c+=vec3(.105,.18,.23)*beam*exp(-abs(length(g*vec2(1.7778,1.))-.094)*86.)*.13;
 }
 c=(c+b*.76)*(1.064-1.31*r);
 float lum=dot(c,vec3(.24,.65,.11));
 c=mix(vec3(lum),c,.86);
 c=max(c-.0014,0.);
 c=c*(2.43*c+.093)/(c*(2.41*c+.72)+.16);
 c=pow(c,vec3(.466,.47,.47));
 c=mix(c,vec3(dot(c,vec3(.24,.65,.11))),smoothstep(.57,1.,lum)*.24);
 c*=vec3(1.032,1.007,.989);
 c+=vec3(.011,.018,.029)*(1.-c)+.023*(hash(gl_FragCoord.xy+fract(t)*77.)-.5);
 gl_FragColor=vec4(clamp(c,0.,1.)*fade,1.);}`,
  {
    img: focused.texture,
    ...Object.fromEntries(blur.map((a, i) => ["b" + i, a[1].texture])),
    fade: 1,
    beam: 0,
    lamp: new T.Vector2(),
  },
);
function pass(m, target) {
  R.setRenderTarget(target);
  plane.material = m;
  R.render(plane, ortho);
}
function draw(t, samples) {
  R.autoClear = false;
  R.setRenderTarget(acc);
  R.clear();
  for (let j = 0; j < samples; j++) {
    let Tm = t + ((j + 0.5) / samples - 0.5) * 0.0125;
    time.value = Tm;
    wide.value = sm((Tm - 44) / 7);
    pose(Tm);
    moon.value
      .set(
        Tm < 30 ? -0.268 : -0.92,
        Tm < 30 ? 0.213 : 0.16,
        Tm < 30 ? -1 : 0.32,
      )
      .normalize();
    if (samples > 1)
      cam.setViewOffset(
        W,
        H,
        (j + 0.5) / samples - 0.5,
        (((j * 7) % samples) + 0.5) / samples - 0.5,
        W,
        H,
      );
    for (let f of actions) f(Tm);
    if (j === 0 && Tm > 29.9 && Tm < 50.45) reflectScene();
    R.setRenderTarget(raw);
    R.clear();
    R.render(scene, cam);
    combine.uniforms.weight.value = 1 / samples;
    pass(combine, acc);
  }

  optical(t);
  pass(lens, focused);

  let src = focused;
  for (let [a, b] of blur) {
    let u = bp.uniforms;
    u.cut.value = src === focused ? 0.4 : 0;
    u.img.value = src.texture;
    u.dir.value.set(1 / a.width, 0);
    pass(bp, a);
    u.cut.value = 0;
    u.img.value = a.texture;
    u.dir.value.set(0, 1 / a.height);
    pass(bp, b);
    src = b;
  }
  let l = V(0, 1.39, 14.95).project(cam);
  finish.uniforms.lamp.value.set(l.x * 0.5 + 0.5, l.y * 0.5 + 0.5);
  finish.uniforms.beam.value =
    (0.63 + 0.59 * sm((t - 2.7) / 1.31)) * (1 - sm((t - 3.98) / 0.33));
  finish.uniforms.fade.value = 1 - sm((t - 56) / 1.46666);
  pass(finish, null);
}
function lattice(x, z) {
  let f = (x, z) => {
    let a = Math.imul(x, 14983391) ^ Math.imul(z, 72255373);
    a = Math.imul(a ^ (a >>> 13), 0x5bd1e995);
    return ((a ^ (a >>> 16)) >>> 0) / 4294967295;
  };
  let i = Math.floor(x),
    j = Math.floor(z),
    a = sm(x - i),
    b = sm(z - j);
  return mix(
    mix(f(i, j), f(i + 1, j), a),
    mix(f(i, j + 1), f(i + 1, j + 1), a),
    b,
  );
}
function altitude(x, z) {
  let d = Math.max(abs(x) * 0.94, Math.max(-z - 75, z - 164) * 0.78);
  let origX = x,
    origZ = z,
    r = 0,
    h = 1;
  for (let k = 0; k < 7; k++) {
    let w = 1 - abs(lattice(x / 97, z / 97) * 2 - 1);
    r += w * w * h;
    h *= 0.56;
    let a = x;
    x = x * 1.73 + z * 1.31;
    z = z * 1.73 - a * 1.31;
  }
  return (
    -57 +
    sm((d - 16) / 198) *
      (40 + 40 * r) *
      (1 -
        0.46 *
          Math.exp(-((origX + 60) ** 2) / 11000) *
          sm((-origZ - 140) / 90) -
        0.26 *
          Math.exp(-((origZ - 60) ** 2) / 7500) *
          sm((-origX - 110) / 70)) +
    sm((d - 24) / 79) * 17
  );
}
function landscape() {
  G = ext;
  let geo = new T.PlaneGeometry(860, 970, 645, 728);
  geo.rotateX(-pi / 2);
  let pos = geo.attributes.position;
  for (let i = 0; i < pos.count; i++) {
    let x = pos.getX(i),
      z = pos.getZ(i);
    pos.setY(i, altitude(x, z));
  }
  geo.computeVertexNormals();
  let rock = mat(0, 0, 0xbadfff).clone();
  rock.fragmentShader = fs
    .replace(
      "if(zone==0.){",
      `if(zone==0.){
 float gr=fb(Q.zy*vec2(.13,.21)+Q.xy*.067);
 float snow=smoothstep(.52,.79,n.y+.49*(gr-.51)+.14*r);
 al*=.022+.76*snow;
 `,
    )
    .replace("den=mix(.0058,.00285,wide);", "den=.00245;")
    .replace("vec3(.031,.109,.19)", "vec3(.026,.091,.156)")
    .replace("if(y< -6.)", "if(y< -16.)");
  rock.uniforms.wide = wide;
  rock.uniforms.t = time;
  mesh(geo, rock);
  box(0, -54, 0, 700, 0.2, 850, 0x43748b);
  let pineGeo = [];
  for (let k = 0; k < 4; k++) {
    let a = [],
      c = [],
      id = [];
    for (let i = 0; i < 94; i++) {
      let y = i / 106 + 0.11,
        u = i * 2.39 + k * 1.131,
        x = cos(u),
        z = sin(u),
        r = (1 - y) ** 0.81 * rand(0.12, 0.29);
      let w = r * rand(0.14, 0.46),
        h = y - r * 0.26 - 0.062;
      let j = a.length / 3,
        cap = rand(0.004, 0.028);
      a.push(
        0,
        y + 0.066,
        0,
        x * r * 0.54 - z * w,
        h + 0.01,
        z * r * 0.54 + x * w,
        x * r,
        h + rand(-0.021, 0.053),
        z * r,
        x * r * 0.54 + z * w,
        h + 0.01,
        z * r * 0.54 - x * w,
        x * 0.44 * r,
        y + cap,
        z * 0.44 * r,
      );
      id.push(
        j,
        j + 1,
        j + 4,
        j + 1,
        j + 2,
        j + 4,
        j + 2,
        j + 3,
        j + 4,
        j + 3,
        j,
        j + 4,
      );
    }
    let g = new T.BufferGeometry();
    g.setAttribute("position", new T.Float32BufferAttribute(a, 3));
    g.setIndex(id);
    g.computeVertexNormals();
    pineGeo.push(g);
  }
  for (let i = 0; i < 2550; i++) {
    let x = pick(sides) * rand(17, 130),
      z = rand(-258, 183),
      h = rand(5, 20) * (1 - 0.48 * sm((abs(x) - 72) / 60)),
      y = altitude(x, z);
    if (
      (x > 0 && y + h > -10) ||
      y > 14 ||
      lattice(x * 0.049, z * 0.046) < 0.19
    )
      continue;
    put(
      pick(pineGeo),
      0x426078,
      0,
      x,
      y,
      z,
      h,
      h,
      h,
      0,
      rand(0, tau),
      rand(-0.09, 0.09),
    );
  }
  const mist = array(450, () => [
    rand(-114, 100),
    rand(-39, -17),
    rand(-237, 137),
    rand(17, 42),
    0x689ac4,
    0.29,
  ]);
  particles(mist, 6);
  const lampsValley = [];
  for (let j = 0; j < 58; j++) {
    let x = rand(-110, -63),
      z = rand(-64, 126),
      y = altitude(x, z);
    if (y > 13 || y < -49) continue;
    box(x, y + 2, z, 4.4, 6, 6.1, wood, 2);
    for (let s of sides) {
      box(
        x + s * 1.18,
        y + 5.23,
        z,
        3.54,
        0.34,
        6.8,
        0xc3e6ee,
        0,
        0,
        0,
        -s * 0.56,
      );
      let a = z + s * 1.42;
      box(x + 2.25, y + 3.33, a, 0.09, 1, 0.78, warm, 7);
      lampsValley.push([x + 2.51, y + 3.33, a, 6.2, warm, 0.86]);
    }
  }
  particles(lampsValley);
  G = bridge;
  let stone = 0x78839a;
  let sh = new T.Shape();
  sh.moveTo(-10, -2);
  sh.lineTo(-10, -50);
  sh.lineTo(-8, -50);
  sh.lineTo(-8, -13);
  sh.absarc(0, -13, 8, pi, 0, true);
  sh.lineTo(8, -50);
  sh.lineTo(10, -50);
  sh.lineTo(10, -2);
  sh.closePath();
  let lamps = [];
  let arch = new T.ExtrudeGeometry(sh, {
    depth: 6,
    bevelEnabled: false,
    curveSegments: 26,
  });
  arch.rotateY(-pi / 2);
  arch.translate(3, 0, 0);
  for (let j = -13; j <= 12; j++) {
    let z = j * 20;
    put(arch, stone, 3, 0, 0, z, 1, 1, 1);
    for (let s of sides) {
      for (let l of [-1, 1]) {
        let zz = z + l * 8.46;
        box(3.43 * s, -4.76, zz, 0.42, 1.12, 0.52, iron, 1);
        box(3.56 * s, -4.71, zz, 0.33, 0.79, 0.43, 0xff9632, 5.77);
        cone(3.54 * s, -4.09, zz, 0.465, 0.438, iron, 1);
        lamps.push([3.81 * s, -4.74, zz, 5.8, warm, 0.99]);
      }
      box(3 * s, -23, z + 10, 1, 42, 3.8, stone, 3);
      box(3 * s, -13, z + 10, 1.5, 0.58, 4.7, 0xbfc4c9, 3);
      for (let e of [-1, 1]) {
        let a = z + 10 + e * 1.88;
        box(3.42 * s, -25, a, 0.41, 43, 0.41, 0x7d8592, 3);
        for (let l = 0; l < 4; l++)
          box(
            3.47 * s,
            -12.1 - 0.28 * l,
            a,
            0.65 + 0.16 * l,
            0.159,
            0.64 + 0.1 * l,
            0x989cac,
            3,
          );
      }
      for (let i = 0; i < 23; i++) {
        let a = (pi * (i + 0.5)) / 23;
        box(
          3 * s,
          -13 + 8.54 * sin(a),
          z + 8.54 * cos(a),
          0.48,
          1.05,
          1.1,
          pick([0x9ca5b3, 0xadb4bd, 0x7d8ca1]),
          3,
          -a,
        );
      }
      box(s * 3.12, -2.36, z, 0.54, 0.42, 20, 0xbfcad8, 3);
      box(s * 3.18, -1.69, z, 0.49, 0.21, 20, 0xe6ffff);
      box(s * 3.22, -0.91, z, 0.075, 0.075, 20, iron, 1);
      for (let i = -10; i < 10; i++)
        box(s * 3.22, -1.25, z + i, 0.043, 0.78, 0.043, iron, 1);
    }
  }
  particles(lamps);
  box(0, -1.98, 0, 6.45, 0.65, 520, stone, 3);
  box(0, -1.62, 0, 6.3, 0.16, 520, 0xe3f6ff);
  for (let s of sides) {
    box(0.97 * s, -1.41, 0, 0.14, 0.19, 520, iron, 1);
    box(0.97 * s, -1.308, 0, 0.19, 0.04, 520, 0xa4b4c9, 1);
  }
  for (let i = -360; i <= 360; i++)
    box(0, -1.52, i * (20 / 29), 2.77, 0.12, 0.27, 0x42343a, 2);
  actions.push((t) => {
    bridge.position.z = -((11 * t) % 20);
    ext.position.z = t < 30 ? -11 * t : -(t - 47) * 11;
  });
}
function engine() {
  G = train;
  const red = 0x9d1c22,
    steel = 0x65768a,
    paint = 0x13444a;
  box(0, -0.16, 7.3, 2.83, 0.43, 14.7, black);
  box(0, 0.29, 8.4, 3.26, 0.15, 11.8, red);
  cyl(0, 1.39, 8.85, 1.146, 10.45, paint, 1, pi / 2);
  for (let z = 4; z < 14; z += 1.38) {
    ring(0, 1.39, z, 1.15, 0.048, brass);
    ring(0, 1.39, z + 0.113, 1.15, 0.02, brass);
  }
  for (let s of sides) {
    for (let j = 0; j < 3; j++)
      bar(
        [1.13 * s, 1.3 - j * 0.17, 4],
        [1.13 * s, 1.3 - j * 0.17, 13.66],
        0.05,
        j ? steel : brass,
        1,
      );
    for (let z = 4.37; z < 14; z += 1.4)
      box(s * 1.14, 1.17, z, 0.14, 0.56, 0.11, brass, 1);
    box(s * 1.46, 0.46, 8, 0.13, 0.09, 11.7, brass, 1);
    for (let z of [1.32, 2.93, 5.05, 7.24, 9.43, 11.51, 13.05]) {
      let r = z > 4 && z < 11 ? 1.07 : 0.715,
        y = -1.31 + r;
      cyl(s * 1.29, y, z, r, 0.23, black, 1, 0, 0, pi / 2);
      ring(1.43 * s, y, z, r * 0.95, 0.075, steel, 1, 0, pi / 2);
      ring(1.44 * s, y, z, r * 0.8, 0.065, red, 1, 0, pi / 2);
      let w = region(0, train);
      G = w;
      w.position.set(s * 1.46, y, z);
      for (let i = 0; i < 8; i++)
        box(0, 0, 0, 0.079, r * 1.6, 0.083, red, 1, (i * pi) / 8);
      cyl(0, 0, 0, 0.21, 0.23, brass, 1, 0, 0, pi / 2);
      actions.push((t) => (w.rotation.x = (t * 11) / r));
      G = train;
    }
    let link = region(0, train);
    G = link;
    box(1.59 * s, -0.24, 7.24, 0.13, 0.19, 4.58, steel, 1);
    for (let z of [5.05, 7.24, 9.43])
      cyl(s * 1.59, -0.24, z, 0.19, 0.2, brass, 1, 0, 0, pi / 2);
    actions.push((t) =>
      link.position.set(
        0,
        0.45 * cos((11 * t) / 1.07),
        0.45 * sin((11 * t) / 1.07),
      ),
    );
    G = train;
    cyl(1.29 * s, -0.12, 12.85, 0.373, 1.64, steel, 1, pi / 2);
    box(s * 1.32, -0.095, 14.62, 0.45, 0.43, 0.33, black);
    cyl(s * 1.32, -0.095, 14.87, 0.31, 0.16, steel, 1, pi / 2);
    cyl(s * 0.99, 0.53, 14.28, 0.197, 0.16, cream, 8, pi / 2);
    ring(s * 0.99, 0.53, 14.38, 0.22, 0.038, brass);
  }
  for (let z of [6.9, 9.5]) {
    cyl(0, 2.61, z, 0.545, 0.54, brass, 1);
    orb(0, 2.88, z, 0.54, 0.34, 0.54, brass, 1);
  }
  cyl(0, 2.88, 12.71, 0.395, 1.22, black, 1);
  cyl(0, 3.37, 12.71, 0.564, 0.34, black, 1);
  cyl(0, 3.53, 12.71, 0.61, 0.09, brass, 1);
  box(0, 1.52, 2.31, 3.49, 3.18, 3.76, paint, 1);
  box(0, 3.19, 2.25, 3.94, 0.26, 4.51, black, 1);
  box(0, 3.35, 2.25, 3.85, 0.1, 4.4, 0xbfe3ff);
  for (let s of sides)
    for (let z of [1.5, 2.95]) {
      box(s * 1.75, 1.82, z, 0.088, 1.45, 1.34, brass, 1);
      box(s * 1.8, 1.82, z, 0.06, 1.23, 1.15, warm, 5);
      box(s * 1.84, 1.82, z, 0.05, 1.25, 0.09, black);
    }
  cyl(0, 1.39, 14.11, 1.195, 0.35, black, 1, pi / 2);
  for (let r of [1.17, 1.04, 0.71, 0.44]) ring(0, 1.39, 14.32, r, 0.042, brass);
  for (let j = 0; j < 24; j++)
    dot(
      0.92 * cos((j * pi) / 12),
      1.39 + 0.92 * sin((j * pi) / 12),
      14.33,
      0.061,
      steel,
      1,
    );
  cyl(0, 1.39, 14.54, 0.41, 0.5, brass, 1, pi / 2);
  cyl(0, 1.39, 14.81, 0.348, 0.12, cream, 16, pi / 2);
  box(0, 0.03, 14.36, 3.58, 0.44, 0.31, red, 1);
  for (let j = -9; j <= 9; j++)
    bar(
      [j * 0.155, -0.15, 14.4],
      [j * 0.19, -1.13, 15.46 - abs(j) * 0.07],
      0.071,
      red,
      1,
    );
  const vents = [];
  for (let s of sides) {
    for (let j = 0; j < 58; j++) {
      let z = 4.46 + j * 0.159;
      dot(s * 1.475, 0.304, z, 0.031, brass, 1);
      if (j % 7 === 0) {
        box(s * 1.4, 0.616, z, 0.038, 0.49, 0.038, brass, 1);
        cyl(s * 1.399, 0.865, z, 0.045, 0.089, brass, 1);
      }
    }
    bar([1.397 * s, 0.847, 4.48], [1.397 * s, 0.847, 13.69], 0.026, brass, 1);
    for (let k = 0; k < 4; k++) {
      let a = 1.19 * s,
        y = 0.414 + 0.097 * k;
      bar([a, y, 5.01], [a, y, 11.44], 0.034, k === 0 ? brass : 0x788087, 1);
      for (let l of [5.1, 8.93, 10.88])
        box(a, y, l, 0.094, 0.1, 0.049, brass, 1);
    }
    for (let z of [1.5, 2.95]) {
      box(s * 1.848, 2.18, z, 0.051, 0.041, 1.31, iron, 1);
      for (let j = 0; j < 9; j++)
        dot(s * 1.78, 0.44, z - 0.64 + 0.16 * j, 0.024, brass, 1);
    }
    for (let k = 0; k < 20; k++) {
      let z = k * 0.115 + 11.82;
      box(1.34 * s, 0.358, z, 0.62, 0.043, 0.046, steel, 1);
    }
    for (let y of [-0.203, 0.113])
      for (let i = 0; i < 9; i++)
        dot(s * (0.19 + i * 0.171), y, 14.53, 0.042, brass, 1);
    for (let j = 0; j < 3; j++) {
      ring(s * 1.32, -0.095, 14.96, 0.28 - 0.048 * j, 0.017, steel);
      ring(s * 0.99, 0.53, 14.393, 0.18 - 0.044 * j, 0.009, brass);
    }
    for (let k = 0; k < 7; k++)
      cyl(s * 1.355, 0.659, 12.055 + k * 0.16, 0.061, 0.581, brass, 1);
    for (let i = 0; i < 8; i++) {
      let b = 0.38 + i * 0.101;
      bar([s * b, 1.26, 14.39], [s * b, 1.64, 14.39], 0.022, steel, 1);
    }
    for (let z of [4.67, 6.18, 7.88, 9.21, 11.32, 12.98]) {
      let a = s * 1.181;
      bar([a, 0.29, z], [a, 1.19, z], 0.045, brass, 1);
      for (let i = 0; i < 5; i++)
        cyl(a, 0.68 + i * 0.046, z, 0.067, 0.021, iron, 1);
    }
    for (let j = 0; j < 320; j++)
      vents.push([
        s * rand(1, 1.85),
        rand(-1, 1),
        rand(),
        rand(0.28, 0.92),
        0xb9d7e1,
        0.25,
      ]);
  }
  particles(vents, 7);
  for (let j = 0; j < 48; j++) {
    let a = (tau * j) / 48;
    dot(1.105 * cos(a), 1.39 + 1.105 * sin(a), 14.37, 0.024, cream, 1);
  }
  for (let r of [0.383, 0.435, 0.514, 0.543])
    ring(0, 1.39, 14.76, r, 0.017, brass);
  for (let j = 0; j < 7; j++) {
    let y = 2.78 + j * 0.095;
    cyl(0, y, 12.71, 0.441 + 0.105 * sm((y - 3.1) / 0.2), 0.046, steel, 1);
  }
  for (let j = 0; j < 23; j++) {
    let x = (j - 11) * 0.151;
    dot(x, -1.08, 15.46 - abs(j - 11) * 0.065, 0.044, brass, 1);
  }
  for (let s of sides) {
    bar([0, -1.115, 15.52], [s * 1.746, -1.115, 14.84], 0.088, red, 1);
    bar([0, -1.17, 15.51], [s * 1.746, -1.17, 14.84], 0.031, brass, 1);
  }
  particles([
    [0, 1.39, 14.95, 6, 0xffbf57, 1.36],
    [0, 1.39, 15, 2.1, cream, 3],
    ...sides.map((s) => [s * 0.99, 0.53, 14.48, 1.47, warm]),
  ]);
  for (let i = 1; i < 27; i++)
    particles([
      [
        0,
        1.39,
        14.9 + i * 0.6,
        1 + i * 0.25,
        cream,
        0.047 / (0.38 + i * 0.055),
      ],
    ]);
  particles(
    array(550, (i) => [
      rand(-1, 1),
      rand(-1, 1),
      i / 550,
      rand(0.86, 2.14),
      pick([0x8eabc7, 0x648395, 0xbddeef]),
      0.48,
    ]),
    3,
  );
  particles(
    array(220, (i) => [
      rand(-1, 1),
      rand(-1, 6),
      i / 220,
      rand(0.043, 0.16),
      warm,
      3,
    ]),
    5,
  );
  particles(
    array(12000, (i) => [
      rand(0, 56),
      rand(0, 56),
      rand(0, 56),
      rand(0.017, 0.092),
      0xd6eaff,
      rand(0.31, 1.6),
    ]),
    2,
  );
}
function coaches() {
  G = train;
  for (let j = 0; j < 5; j++) {
    let car = region(0, train);
    G = car;
    actions.push((t) => (car.visible = j === 0 || t < 7.4 || t > 44.7));
    let z = -10 - 20 * j,
      col = [0xff9a32, 0x42eb9f, 0x3bc9fc, 0xff532a, 0xb991ff][j];
    box(0, -0.215, z, 4.46, 0.36, 19.86, 0x193146, 1);
    for (let s of sides) {
      for (let i of [-8, -6, 6, 8]) {
        cyl(1.46 * s, -0.7, z + i, 0.605, 0.4, black, 1, 0, 0, pi / 2);
        ring(1.68 * s, -0.7, z + i, 0.49, 0.07, iron, 1, 0, pi / 2);
      }
      box(2.2 * s, 0.37, z, 0.112, 0.78, 19.81, 0x163647, 1);
      for (let y of [0.08, 0.661, 0.76, 2.45, 2.61])
        box(2.27 * s, y, z, 0.075, 0.041, 19.8, brass, 1);
      box(2.2 * s, 2.75, z, 0.12, 0.59, 19.8, 0x153447, 1);
      for (let i = -9; i < 10; i += 2) {
        let u = z + i;
        for (let k of sides) {
          box(2.2 * s, 1.59, u + k * 0.92, 0.17, 1.78, 0.17, 0x244057, 1);
          box(2.3 * s, 1.59, u + k * 0.813, 0.053, 1.78, 0.047, brass, 1);
        }
        for (let a of [-0.61, 0.61])
          box(2.26 * s, 1.59, u + a, 0.044, 1.68, 0.04, brass, 1);
        for (let a of [-0.73, 0.73])
          box(2.22 * s, 1.59, u + a, 0.127, 1.68, 0.102, black);
        if (j === 0) {
          let deco = region(0, car);
          G = deco;
          box(2.22 * s, 1.58, u, 0.043, 1.64, 1.64, col, 4.94);
          actions.push((t) => (deco.visible = t > 40));
          G = car;
        }
        if (j > 0) {
          box(2.2 * s, 1.6, u, 0.055, 1.66, 1.64, col, 4.79);
          box(2.25 * s, 2.03, u, 0.107, 0.079, 1.75, black);
        }
      }
    }
    box(0, 3.066, z, 4.68, 0.22, 19.89, iron, 1);
    put(round, 0xc9dff5, 0, 0, 3.221, z, 4.55, 0.208, 19.8);
  }
}
landscape();
engine();
coaches();
function lathe(points, n = 32) {
  return new T.LatheGeometry(
    points.map((a) => new T.Vector2(...a)),
    n,
  );
}
const cutGem = new T.OctahedronGeometry(1, 0);
const goblet = lathe([
  [0.0002, 0],
  [0.052, 0],
  [0.058, 0.003],
  [0.054, 0.007],
  [0.011, 0.013],
  [0.004, 0.022],
  [0.0035, 0.123],
  [0.01, 0.135],
  [0.042, 0.149],
  [0.061, 0.177],
  [0.067, 0.207],
  [0.064, 0.251],
  [0.059, 0.282],
  [0.054, 0.282],
  [0.061, 0.211],
  [0.055, 0.186],
  [0.03, 0.158],
  [0.01, 0.153],
]);
const glassware = shader(
  vs,
  `varying vec3 P,N,A;
void main(){
 vec3 n=normalize(N);vec3 v=normalize(cameraPosition-P);
 vec3 r=reflect(-v,n);
 float a=pow(1.-abs(dot(n,v)),3.);
 float b=pow(max(0.,dot(vec3(.76,.56,.31),r)),28.)+pow(max(0.,dot(vec3(-.66,.61,-.44),r)),48.);
 float e=pow(1.-abs(r.y-.23)*.5,35.);
 gl_FragColor=vec4((vec3(.98,.65,.36)*(b*3.2+e*.54)+vec3(.7,.82,.97)*(.007+a*.42)),1.);
}`,
  {},
  {
    transparent: true,
    blending: T.AdditiveBlending,
    depthWrite: false,
    side: T.DoubleSide,
  },
);
function stemware(x, y, z) {
  let m = mesh(goblet, glassware, x, y, z);
  ring(x, y + 0.282, z, 0.056, 0.0018, 0xffdb9e, 1, pi / 2);
  ring(x, y + 0.005, z, 0.057, 0.003, 0xa5aaa0, 1, pi / 2);
  cyl(x, y + 0.075, z, 0.0037, 0.129, 0xaaa18d, 1);
  orb(x, y + 0.178, z, 0.057, 0.038, 0.057, 0x780b27, 1);
  cyl(x, y + 0.199, z, 0.061, 0.027, 0x520b19, 1);
}
const pot = lathe([
  [0, 0],
  [0.055, 0],
  [0.059, 0.012],
  [0.051, 0.022],
  [0.061, 0.048],
  [0.068, 0.097],
  [0.052, 0.124],
  [0.026, 0.155],
  [0.028, 0.187],
  [0.035, 0.199],
  [0.023, 0.2],
]);
const petal = new T.PlaneGeometry(1, 1, 5, 7);
{
  let p = petal.attributes.position;
  for (let j = 0; j < p.count; j++) {
    let v = p.getY(j) + 0.5,
      x = p.getX(j);
    p.setXYZ(
      j,
      x * sqrt(Math.max(0, 1 - (v - 0.6) ** 2 * 2.7)),
      v - 0.42 * x * x * v,
      0.43 * v * v - 0.41 * x * x,
    );
  }
  petal.computeVertexNormals();
}
function roses(x, y, z, i) {
  put(pot, 0x155655, 1, x, y, z, 1, 1, 1);
  for (let Y of [0.012, 0.121, 0.189])
    ring(x, y + Y, z, Y > 0.14 ? 0.031 : 0.056, 0.004, brass, 1, pi / 2);
  let hue =
    i % 3 === 0
      ? [0xecceae, 0xe89c7a, 0xffefd7]
      : [0xad0c32, 0xc10a27, 0xd6313e];
  for (let j = 0; j < 5; j++) {
    let a = j * 2.4 + i,
      len = j ? 0.126 : 0.025;
    let p = x + len * cos(a),
      q = z + len * sin(a),
      h = y + rand(0.273, 0.37) + (j ? 0 : 0.1);
    bar([x, y + 0.17, z], [p, h, q], 0.0035, 0x435725);
    for (let k = 0; k < 4; k++)
      put(
        petal,
        0x385826,
        0,
        mix(x, p, 0.63),
        mix(y + 0.16, h, 0.67),
        mix(z, q, 0.63),
        0.066,
        0.116,
        0.047,
        0.61,
        k * 2.39,
        a,
      );
    for (let k = 0; k < 16; k++) {
      let r = k / 16,
        t = k * 2.4 + a;
      put(
        petal,
        pick(hue),
        0,
        p + 0.033 * r * cos(t),
        h + 0.042 - 0.034 * r,
        q + 0.033 * r * sin(t),
        0.049,
        0.054,
        0.058,
        0.69 * r,
        pi * 0.5 - t,
        0.16,
      );
    }
  }
}
const linen = new T.PlaneGeometry(1, 1, 76, 56);
{
  let p = linen.attributes.position;
  for (let j = 0; j < p.count; j++) {
    let x = p.getX(j) * 1.99,
      z = p.getY(j) * 1.51;
    let h = Math.max(0, abs(x) - 0.661),
      d = Math.max(0, abs(z) - 0.453),
      l = Math.hypot(h, d);
    let wave =
      (h > d
        ? sin(33 * z + 2 * h) + 0.56 * sin(17 * z + 1)
        : sin(26 * x) + 0.43 * sin(x * 51 + 4 * d)) * 0.016;
    p.setXYZ(
      j,
      x + Math.sign(x) * h * (-0.966 + wave * 2.8),
      -l + wave * l + 0.002 * cos(x * 14 + z * 9),
      z + Math.sign(z) * d * (-0.941 + wave * 2.3),
    );
  }
  linen.computeVertexNormals();
}
const flute = new T.CylinderGeometry(0.098, 0.198, 0.264, 96, 6, true);
{
  let p = flute.attributes.position;
  for (let j = 0; j < p.count; j++) {
    let x = p.getX(j),
      z = p.getZ(j),
      y = p.getY(j),
      a = Math.atan2(x, z);
    let f = 1 + 0.046 * cos(a * 32) + 0.067 * cos(y * 31);
    p.setXYZ(j, x * f, y, z * f);
  }
  flute.computeVertexNormals();
}
function tables(x, z, s, i) {
  put(linen, 0xffebcc, 0, x, 0.844, z, 1, 1, 1);
  for (let f of sides) {
    let u = z + f * 0.245,
      p = s * 1.214;
    cyl(p, 0.856, u, 0.191, 0.012, brass, 1);
    cyl(p, 0.87, u, 0.181, 0.019, 0xfdf6e4);
    ring(p, 0.881, u, 0.167, 0.006, brass, 1, pi / 2);
    cyl(p, 0.881, u, 0.129, 0.012, 0xfdf5dd);
    let cloth = i % 2 ? 0x4f1220 : 0x133433;
    put(round, cloth, 0, p, 0.9, u, 0.119, 0.022, 0.225, 0, 0.37 * f);
    ring(p, 0.911, u, 0.042, 0.007, brass, 1, 0.05, 0.37 * f, 0);
    for (let side of sides) {
      let a = p + 0.228 * side;
      put(round, 0xbecbcd, 1, a, 0.862, u + 0.061 * f, 0.023, 0.013, 0.144);
      box(a, 0.862, u - 0.047 * f, 0.009, 0.009, 0.081, 0xbbbfc8, 1);
      if (side > 0)
        for (let k = -1; k <= 1; k++)
          box(
            a + 0.009 * k,
            0.864,
            u - 0.114 * f,
            0.003,
            0.006,
            0.071,
            0xede6d7,
            1,
          );
      else orb(a, 0.861, u - 0.106 * f, 0.02, 0.006, 0.064, 0xcad4d7, 1);
    }
    stemware(1.589 * s, 0.852, u);
  }
  let p = 1.79 * s;
  cyl(p, 0.871, z, 0.103, 0.044, brass, 1);
  cyl(p, 1.139, z, 0.016, 0.507, brass, 1);
  for (let j = 0; j < 5; j++)
    cyl(
      p,
      0.889 + j * 0.018,
      z,
      0.091 - j * 0.012,
      0.014,
      j % 2 ? black : brass,
      1,
    );
  orb(p, 1.08, z, 0.042, 0.099, 0.042, brass, 1);
  put(flute, 0xffbd66, 5.65, p, 1.383, z, 1, 1, 1);
  for (let f of sides)
    ring(
      p,
      1.383 + f * 0.132,
      z,
      f < 0 ? 0.194 : 0.096,
      0.005,
      brass,
      1,
      pi / 2,
    );
  dot(p, 1.525, z, 0.023, brass, 1);
  for (let k = 0; k < 24; k++) {
    let a = (tau * k) / 24;
    put(
      cutGem,
      0xffc06d,
      4.35,
      p + 0.193 * cos(a),
      1.221,
      z + 0.193 * sin(a),
      0.008,
      0.033,
      0.008,
    );
  }
  roses(s * 0.892, 0.851, z, i);
}
function lustre(z) {
  for (let j = 0; j < 4; j++)
    cyl(0, 2.88 - j * 0.036, z, 0.287 - j * 0.059, 0.031, brass, 1);
  cyl(0, 2.689, z, 0.028, 0.331, brass, 1);
  orb(0, 2.585, z, 0.143, 0.138, 0.143, 0xffdd94, 8);
  for (let i = 0; i < 24; i++) {
    let a = (i * tau) / 24;
    for (let j = 0; j < 7; j++) {
      let q = j / 6,
        r = 0.11 + 0.195 * sin((q + 0.045) * pi);
      let col = pick([0xffcc79, 0xffdf9a, 0xffeed9, 0xcab994]);
      put(
        cutGem,
        col,
        j % 2 ? 1 : 4.19 + rand(0, 1.5),
        r * cos(a),
        2.795 - 0.457 * q,
        z + r * sin(a),
        0.031,
        0.052,
        0.03,
        0.24,
        a,
        0.22,
      );
    }
  }
  for (let r of [0.119, 0.304])
    ring(0, r < 0.2 ? 2.36 : 2.592, z, r, 0.011, brass, 1, pi / 2);
  dot(0, 2.347, z, 0.063, brass, 1);
}
const velvet = 0x8e1426,
  walnut = 0x62241b,
  teal = 0x184241;
function portal(z, w, h, c, light) {
  let n = 0.86;
  for (let s of sides) {
    box(s * (n + w) * 0.5, h * 0.5, z, w - n, h, 0.23, c, 2);
    for (let a of [0, 0.16, 0.265]) {
      let r = n + a;
      box(s * r, 0.94, z, 0.082, 1.88, 0.43, a === 0.16 ? c : brass, 1);
    }
    for (let j = 0; j < 5; j++)
      box(
        s * 0.984,
        0.08 + j * 0.042,
        z,
        0.32 - j * 0.025,
        0.055,
        0.55,
        brass,
        1,
      );
    for (let u of sides) {
      box(s * 1.52, 1.61, z + u * 0.175, 0.23, 0.46, 0.15, brass, 1);
      orb(s * 1.52, 1.61, z + u * 0.27, 0.092, 0.203, 0.093, light, 7);
      for (let a of [-0.22, 0.22])
        cone(
          s * 1.52,
          1.61 + a,
          z + u * 0.27,
          0.127,
          0.16,
          brass,
          1,
          a < 0 ? pi : 0,
        );
    }
  }
  box(0, (h + 2.74) * 0.5, z, n * 2, h - 2.74, 0.23, c, 2);
  let shape = new T.Shape();
  shape.moveTo(-n, 1.88);
  shape.absarc(0, 1.88, n, pi, 0, true);
  shape.lineTo(n, 2.75);
  shape.lineTo(-n, 2.75);
  shape.closePath();
  mesh(
    new T.ExtrudeGeometry(shape, {
      depth: 0.23,
      bevelEnabled: false,
      curveSegments: 26,
    }),
    mat(G.idx, 2, c),
    0,
    0,
    z - 0.115,
  );
  for (let a of [0, 0.16, 0.265]) {
    for (let s of sides)
      ring(0, 1.88, z + s * 0.142, n + a, 0.049, brass, 1, 0, 0, 0, pi);
  }
  for (let j = 0; j <= 16; j++) {
    let a = (pi * j) / 16;
    for (let s of sides)
      dot(0.976 * cos(a), 1.88 + 0.976 * sin(a), z + s * 0.156, 0.04, cream, 4);
  }
  box(0, 0.01, z, 1.74, 0.04, 0.48, brass, 1);
}
function dining() {
  G = dine;
  portal(-20, 2.28, 3.04, walnut, warm);
  box(0, 1.55, 0, 4.4, 3.1, 0.19, walnut, 2);
  box(0, -0.08, -10, 4.45, 0.16, 20, walnut, 2);
  let rug = mat(1, 0, 0xa02321).clone();
  rug.fragmentShader = fs.replace(
    "if(zone==1.){",
    `if(zone==1.){
 float pat=abs(abs(P.x)+abs(fract(z)-.5)-.38);
 float edge=abs(abs(P.x)-.51);
 al=mix(al,vec3(.95,.44,.087),.66*(1.-smoothstep(.006,.021,min(pat,edge))));
 vec2 q=vec2(x,abs(fract(z)-.5));
 float petals=sin(atan(q.y,q.x)*16.)*.025;
 float f=abs(length(q)+petals-.186);
 al=mix(al,vec3(.95,.477,.13),.71*(1.-smoothstep(.005,.015,f)));
 al*=.81+.22*sin(q.y*126.)*cos(q.x*115.);`,
  );
  mesh(new T.BoxGeometry(1.2, 0.018, 20), rug, 0, 0.01, -10);
  box(0, 2.964, -10, 4.36, 0.1, 20, 0x49221c, 2);
  for (let s of sides) {
    box(2.12 * s, 0.406, -10, 0.146, 0.812, 20, walnut, 2);
    for (let y of [0.15, 0.74, 0.819, 2.42, 2.51, 2.73])
      box(2 * s, y, -10, 0.209, 0.048, 20, brass, 1);
    for (let j = 0; j < 5; j++)
      box(
        (2 - j * 0.094) * s,
        2.61 + 0.064 * j,
        -10,
        0.23,
        0.115,
        20,
        j % 2 ? brass : walnut,
        j % 2 ? 1 : 2,
      );
    for (let x of [0.54, 0.61, 1.36])
      box(s * x, 2.896, -10, 0.036, 0.041, 20, brass, 1);
  }
  let glows = [];
  const shade = new T.CylinderGeometry(0.116, 0.219, 0.25, 32, 1, true);
  for (let i = 0; i < 10; i++) {
    let z = -1 - i * 2;
    box(0, 2.887, z + 1, 3.45, 0.074, 0.142, walnut, 2);
    for (let s of sides) {
      for (let f of sides) {
        box(s * 2.08, 1.62, z + 0.946 * f, 0.21, 1.66, 0.125, walnut, 2);
        for (let a = 0; a < 5; a++) {
          let p = z + f * (0.93 - a * 0.049);
          put(
            round,
            a % 2 ? 0x741128 : velvet,
            0,
            s * (1.986 + 0.048 * sin(a * 2)),
            1.64,
            p,
            0.116,
            1.766,
            0.084,
            0,
            0,
            0,
          );
        }
        orb(s * 1.986, 1.41, z + f * 0.835, 0.11, 0.03, 0.157, brass, 1);
        for (let j = 0; j < 4; j++)
          bar(
            [1.882 * s, 1.41, z + f * 0.85],
            [1.874 * s, 1.26 - j * 0.018, z + f * (0.81 + j * 0.024)],
            0.005,
            brass,
            1,
          );
        orb(s * 1.877, 1.227, z + f * 0.85, 0.026, 0.065, 0.028, brass, 1);
      }
      box(2.078 * s, 2.29, z, 0.11, 0.042, 1.55, brass, 1);
      if (i === 1 && s === 1) continue;
      let x = 1.39 * s;
      for (let f of sides) {
        put(round, velvet, 0, x, 0.443, z + f * 0.713, 1.376, 0.225, 0.533);
        put(
          round,
          velvet,
          0,
          x,
          0.806,
          z + f * 0.923,
          1.376,
          0.929,
          0.148,
          0.054 * f,
        );
        for (let k = 0; k < 10; k++) {
          let a = x - 0.59 + k * 0.131;
          put(
            round,
            0x711727,
            0,
            a,
            0.839,
            z + f * 0.909,
            0.129,
            0.81,
            0.198,
            0.054 * f,
          );
        }
        for (let a of [-0.51, 0, 0.51]) {
          dot(x + a, 1.156, z + f * 0.802, 0.017, brass, 1);
        }
        for (let k of sides) {
          cyl(x + 0.654 * k, 0.835, z + f * 0.923, 0.026, 0.81, brass, 1);
          dot(x + 0.654 * k, 1.246, z + f * 0.923, 0.044, brass, 1);
        }
        put(round, walnut, 2, x, 0.276, z + f * 0.732, 1.29, 0.31, 0.422);
        box(x, 1.269, z + f * 0.923, 1.323, 0.034, 0.098, brass, 1);
      }
      cyl(x, 0.4, z, 0.096, 0.8, brass, 1);
      cyl(x, 0.047, z, 0.34, 0.094, walnut, 2);
      tables(x, z, s, i);
      glows.push([1.778 * s, 1.368, z, 1.12, warm, 0.36]);
    }
    lustre(z);
    glows.push([0, 2.54, z, 1.77, warm, 0.51]);
  }
  particles(glows);
  particles(
    array(390, () => [
      rand(-2, 2),
      rand(0.2, 2.84),
      rand(-19, 0),
      rand(0.014, 0.059),
      cream,
      0.38,
    ]),
    1,
  );
}
dining();
function shell(rad, z, y, len, frag) {
  let m = shader(
    "varying vec3 P;void main(){P=(modelMatrix*vec4(position,1.)).xyz;gl_Position=projectionMatrix*viewMatrix*vec4(P,1.);}",
    `uniform float t;varying vec3 P;${grain}
 void main(){vec3 D=normalize(P-cameraPosition);vec3 c=vec3(0.);${frag}
 gl_FragColor=vec4(c,1.);}`,
    {},
    { side: T.BackSide },
  );
  if (rad === 14) {
    let cap = mesh(new T.PlaneGeometry(34, 34), m, 0, 0, -59.55);
    cap.rotation.y = pi;
    m.fragmentShader = m.fragmentShader
      .replace(
        "vec3 c=vec3(0.);",
        "if(P.z< -59.3&&length(vec2(P.x,max(0.,P.y-1.11)))<2.32)discard;vec3 c=vec3(0.);",
      )
      .replace(
        "float h=clamp(.17+P.y*.069",
        "vec3 Q=cameraPosition+D*min(28.,13.9/length(D.xy));float h=clamp(.17+Q.y*.069",
      )
      .replace("uv=P.xz/(1.+.14*P.y)", "uv=Q.xz/(1.+.14*Q.y)")
      .replace("P.x*1.23-P.y*.43", "Q.x*1.23-Q.y*.43")
      .replace("P.z*.73", "Q.z*.73");
  }
  let h = mesh(new T.CylinderGeometry(rad, rad, len, 96, 1, true), m, 0, y, z);
  h.rotation.x = pi / 2;
  return h;
}
function vault(rad, y, z, n, c) {
  for (let i = 0; i <= n; i++) {
    let u = z - 10 + (i * 20) / n;
    ring(0, y, u, rad, 0.062, c, 1, 0, 0, 0, pi);
    for (let s of sides) {
      box(s * rad, y / 2, u, 0.115, y, 0.124, c, 1);
      for (let k = 0; k < 3; k++)
        cyl(s * rad, y - 0.1 * k, u, 0.099 + k * 0.021, 0.053, brass, 1);
    }
  }
  for (let a = 0; a <= 12; a++) {
    let x = rad * cos((pi * a) / 12),
      h = y + rad * sin((pi * a) / 12);
    cyl(x, h, z, 0.027, 20, c, 1, pi / 2);
  }
}
function fungi() {
  let hats = [],
    stipe = lathe([
      [0.21, 0],
      [0.15, 0.12],
      [0.073, 0.64],
      [0.08, 0.88],
      [0.17, 0.97],
      [0.39, 1],
    ]);
  for (let k = 0; k < 4; k++) {
    let low = k * 0.094;
    let g = lathe(
      [
        [0.02, 0.04],
        [0.12, 0.037],
        [0.22, 0.006],
        [0.47, -0.059],
        [0.85, -0.125],
        [1, -0.091],
        [0.968, -0.032],
        [0.796, 0.148 + low * 0.63],
        [0.501, 0.25 + low],
        [0.24, 0.311 + low * 1.12],
        [0, 0.318 + low * 1.26],
      ],
      56,
    );
    let p = g.attributes.position;
    for (let i = 0; i < p.count; i++) {
      let x = p.getX(i),
        z = p.getZ(i),
        a = Math.atan2(x, z);
      let f =
        1 +
        0.096 * sin(3 * a + k) +
        0.048 * sin(7 * a + k) +
        0.029 * cos(13 * a);
      p.setXYZ(
        i,
        x * f,
        p.getY(i) + 0.053 * sin(5 * a + k) * Math.hypot(x, z) + 0.086 * x,
        z * f,
      );
    }
    g.computeVertexNormals();
    hats.push(g);
  }
  let spore = [];
  for (let side of sides) {
    for (let j = 0; j < 20; j++) {
      let z = -20.71 - j * 0.97 + rand(-0.31, 0.32),
        x = rand(0.92, 1.32) * side,
        y = rand(0.12, 0.34),
        h = rand(0.17, 0.619),
        col = pick([0x3ef5e1, 0x5dcedc, 0x51e9e3, 0xff884e, 0xff9f58]);
      if (j === 7 && side === -1) {
        h = 0.844;
        x = -1.05;
        col = 0xff794a;
      }
      if (j === 10 && side === 1) {
        h = 0.71;
        x = 1.03;
        col = 0x6fffdb;
      }
      for (let k = 0; k < 7; k++) {
        let l = h * (1 - k * 0.12),
          r = l * rand(0.39, 0.66),
          a = x + rand(-0.23, 0.22),
          q = z + 0.245 * sin(k * 2.39),
          tilt = rand(-0.18, 0.18);
        put(stipe, 0xc0e7c4, 2.4, a, y - 0.09, q, r, l + 0.09, r, 0, 0, tilt);
        a -= sin(tilt) * l;
        put(pick(hats), col, 2.5, a, y + l, q, r, r, r, 0, k * 2.4, tilt);
        spore.push([a, y + l - 0.027, q, 4.9 * r, col, 0.51]);
      }
    }
  }
  particles(spore);
}
function fern() {
  const pinna = new T.PlaneGeometry(1, 1, 2, 6);
  let p = pinna.attributes.position;
  for (let j = 0; j < p.count; j++) {
    let x = p.getX(j),
      q = p.getY(j) + 0.5;
    p.setXYZ(j, x * (1 - q) ** 0.51, q, 0.21 * q * q + 0.26 * abs(x));
  }
  pinna.computeVertexNormals();
  for (let s of sides)
    for (let i = 0; i < 115; i++) {
      let z = rand(-39.91, -20.3),
        x = s * rand(0.92, 2.05),
        y = rand(0.18, 0.37),
        h = rand(0.24, 1.05),
        u = rand(0, tau),
        k = rand(0.5, 1.46);
      let p = [x, y, z];
      for (let j = 1; j <= 16; j++) {
        let q = j / 16,
          t = q * h,
          r = t * 0.74;
        let a = x + r * cos(u),
          b = y + t * (k - 0.42 * q),
          c = z + r * sin(u),
          l = 0.171 * h * (1 - q) ** 0.52;
        bar(p, [a, b, c], 0.0045, 0xaec460);
        p = [a, b, c];
        for (let side of sides)
          put(
            pinna,
            pick([0x498133, 0x418749, 0x52a949, 0x8db547]),
            2.6,
            a,
            b,
            c,
            l * 0.234,
            l,
            l,
            1.06,
            pi / 2 - u + side * 1.21,
            0.46,
          );
      }
    }
}
function moths() {
  for (let i = 0; i < 7; i++) {
    let moth = region(2, wild),
      u = i * 1.76;
    let wings = [];
    for (let s of sides) {
      G = region(2, moth);
      wings.push(G);
      for (let j = 0; j < 2; j++) {
        let h = j ? 0.052 : 0.093,
          w = j ? 0.048 : 0.061;
        put(
          small,
          0x172b3b,
          0,
          s * h,
          0,
          j ? 0.064 : -0.009,
          h,
          0.004,
          w,
          0,
          s * 0.27,
          0,
        );
        put(
          small,
          i % 3 ? 0x5aaeff : 0xffaf54,
          4.74,
          s * h,
          0,
          j ? 0.064 : -0.009,
          h * 0.84,
          0.005,
          w * 0.78,
          0,
          s * 0.27,
          0,
        );
        for (let k = -2; k < 3; k++)
          bar(
            [0, 0.007, 0.029],
            [s * h * 1.69, 0.007, (j ? 0.06 : -0.021) + w * k * 0.207],
            0.0018,
            black,
          );
      }
    }
    actions.push((t) => {
      let q = t - 15;
      moth.position.set(
        0.84 * sin(u + q * 1.52),
        1.31 + 0.46 * cos(q * 2.13 + i * 5),
        -22.86 - 1.89 * i - 0.511 * q + sin(q + i),
      );
      moth.rotation.set(
        0.16 * cos(t),
        1 + 0.84 * sin(t * 1.5 + i),
        0.34 * cos(3 * q + i),
      );
      wings.forEach(
        (g, j) =>
          (g.rotation.z = (2 * j - 1) * (0.41 + 0.84 * sin(26 * q + u))),
      );
    });
  }
  G = wild;
}

function garden() {
  G = wild;
  shell(
    3.21,
    -30,
    1,
    20,
    `float f=fb(P.xz*1.74+P.yz+t*.053);c=mix(vec3(.002,.012,.021),vec3(.021,.235,.273),f*f*max(P.y-.36,0.));c+=pow(max(0.,dot(D,normalize(vec3(.43,.64,-.52)))),12.)*vec3(.48,.82,.39);`,
  );
  vault(2.42, 1.73, -30, 10, 0x34605a);
  portal(-40, 3.8, 4.42, teal, 0x6affcb);
  box(0, -0.17, -30, 6, 0.26, 20, 0x122931);
  for (let j = 0; j < 55; j++) {
    let z = -20.17 - j * 0.363;
    box(
      0,
      rand(-0.064, -0.048),
      z,
      1.54,
      0.12,
      0.348,
      pick([0x856039, 0x76513b, 0x6e4533]),
      2,
    );
    for (let s of sides) dot(0.604 * s, 0.014, z, 0.019, brass, 1);
  }
  let leaf = new T.PlaneGeometry(1, 1, 4, 9),
    u = leaf.attributes.position;
  for (let j = 0; j < u.count; j++) {
    let x = u.getX(j),
      q = u.getY(j) + 0.5;
    u.setXYZ(
      j,
      x * sin(pi * q) ** 0.67,
      q - 0.49 * q * q,
      0.62 * q * q + 0.135 * abs(x) * sin(pi * q),
    );
  }
  leaf.computeVertexNormals();
  let green = [0x72ad2e, 0x1d7e41, 0x0c6754, 0x43a344, 0x9aca36, 0x218344];
  let spore = [];
  for (let s of sides) {
    box(1.76 * s, 0.13, -30, 1.91, 0.37, 20, 0x233928);
    for (let i = 0; i < 148; i++) {
      let z = rand(-39.9, -20.1),
        x = rand(1.02, 2.52) * s,
        h = rand(0.26, 1.74) * (abs(x) - 0.3);
      put(small, 0x27612d, 0, x, 0.24, z, 0.46, 0.25, 0.37);
      for (let a = 0; a < 8; a++) {
        let l = Math.min((abs(x) - 0.54) * 1.02, h * rand(0.55, 1.08));
        put(
          leaf,
          pick(green),
          2.6,
          x,
          0.33,
          z,
          l * rand(0.18, 0.48),
          l * 1.48,
          l * 0.88,
          rand(-0.68, 0.22),
          a * 2.39,
          rand(-0.56, 0.56),
        );
      }
    }
    for (let j = 0; j < 64; j++) {
      let z = rand(-39.92, -20.23),
        x = rand(0.13, 2.36) * s,
        h = 1.73 + sqrt(2.42 ** 2 - x * x),
        l = rand(0.22, abs(x) > 0.97 ? 2.36 : 1.04);
      let prev = [x, h, z];
      for (let k = 1; k <= 10; k++) {
        let a = x + 0.08 * sin(k * 0.65),
          b = h - (l * k) / 10,
          d = z + 0.094 * cos(k * 0.73);
        bar(prev, [a, b, d], 0.012, 0x44752d);
        prev = [a, b, d];
        put(
          leaf,
          pick(green),
          2.6,
          a,
          b,
          d,
          0.18,
          0.35,
          0.29,
          pi * 0.82,
          k * 2.4,
          0.74 * sin(k),
        );
        if (rand() < 0.09) {
          let w = rand(0.28, 0.65);
          for (let i = 0; i < 24; i++) {
            let angle = i * 2.4,
              l = 0.082 * (1 - i / 26);
            put(
              petal,
              pick([0x955bc0, 0xb390cc, 0xeccdef, 0xaa68b5]),
              0,
              a + 0.31 * l * cos(angle),
              b - (i * w) / 24,
              d + 0.31 * l * sin(angle),
              l,
              l,
              l,
              2.45,
              angle,
              0,
            );
          }
        }
      }
    }
  }
  fungi();
  fern();
  moths();
  particles(
    array(720, () => [
      rand(-2.27, 2.27),
      rand(0.12, 3.48),
      rand(-40, -20),
      rand(0.057, 0.266),
      pick([0xfaff51, 0xffbc28, 0xffe26e]),
      rand(0.81, 3.2),
    ]),
    1,
  );
}
garden();
function shoals() {
  const profile = [
    [1, 0],
    [0.82, 0.149],
    [0.42, 0.258],
    [0.14, 0.28],
    [-0.33, 0.216],
    [-0.67, 0.093],
    [-0.79, 0.084],
    [-1.21, 0.287],
    [-1.08, 0.044],
    [-1.05, 0],
  ];
  let pts = [];
  for (let s of sides)
    for (let [x, y] of s < 0 ? profile.slice().reverse() : profile)
      pts.push(new T.Vector2(x, y * s));
  const g = new T.ExtrudeGeometry(new T.Shape(pts), {
    depth: 0.061,
    bevelEnabled: false,
  });
  for (let i = 0; i < 9; i++) {
    let school = region(3, sea);
    G = school;
    let s = i % 2 ? 1 : -1;
    for (let j = 0; j < 68; j++) {
      let q = rand(-1, 1),
        p = rand(-1, 1),
        r = Math.sqrt(1 - p * p);
      let x = s * (4.4 + p * 2.35 + rand(0.4, 1.8)),
        y = rand(-0.85, 0.85) * r + 2.01 + i * 0.68 + 0.71 * sin(p * 1.72),
        z = q * r * 1.3 - 42 - i * 1.91,
        l = rand(0.071, 0.219);
      let col = pick([0x6ab8ca, 0x24526a, 0x36768b, 0x23415c]);
      put(
        g,
        col,
        2.77,
        x,
        y,
        z,
        l,
        l,
        l,
        rand(-0.4, 0.4),
        s < 0 ? 0.29 : pi - 0.26,
        0.35 * cos(p * 2) + rand(-0.26, 0.26),
      );
    }
    actions.push((t) => {
      school.position.x = s * 1.19 * cos(t * 1.31 + i);
      school.position.y = 0.38 * sin(t + i * 4.6);
    });
  }
}
function reef() {
  for (let s of sides) {
    for (let j = 0; j < 65; j++) {
      let x = rand(2.84, 5.3) * s,
        z = rand(-59.61, -40.3),
        col = pick([0xe44c3f, 0x85e2d5, 0xfc964e, 0xe28173, 0x7cb6b3]),
        h = rand(0.115, 0.41);
      function node(p, a, h, k) {
        let v = [
          p[0] + sin(a) * h,
          p[1] + h * cos(a),
          p[2] + rand(-0.09, 0.09),
        ];
        bar(p, v, 0.005 + k * 0.006, col, 2.81);
        dot(...v, 0.008 + k * 0.006, col, 2.81);
        if (k > 0)
          for (let u of sides)
            node(v, a + u * rand(0.12, 0.72), h * 0.84, k - 1);
      }
      node([x, -0.31, z], rand(-0.32, 0.32), h, 5);
    }
  }
}

function shark() {
  let sh = region(3, sea);
  G = sh;
  const skin = 0x51637a,
    white = 0xb3cad5;
  let nodes = [
    [-3.62, 0.015, 0.04],
    [-3.41, 0.148, 0.329],
    [-3, 0.35, 0.544],
    [-2.65, 0.468, 0.62],
    [-2.25, 0.586, 0.69],
    [-1.53, 0.689, 0.72],
    [-0.7, 0.716, 0.71],
    [0, 0.66, 0.62],
    [1, 0.486, 0.46],
    [1.84, 0.311, 0.327],
    [2.5, 0.182, 0.2],
    [2.84, 0.162, 0.13],
    [3.16, 0.065, 0.044],
  ];
  let path = new T.CatmullRomCurve3(nodes.map((v) => V(...v))),
    pts = path.getPoints(66),
    geo = new T.BufferGeometry(),
    a = [],
    idx = [];
  pts.forEach(({ x, y, z }, j) => {
    for (let k = 0; k < 40; k++) {
      let u = (k * tau) / 40;
      a.push(x, y * sin(u), z * cos(u));
      let i = j * 40 + k,
        l = j * 40 + ((k + 1) % 40);
      if (j) idx.push(i - 40, i, l, l, l - 40, i - 40);
    }
  });
  geo.setAttribute("position", new T.Float32BufferAttribute(a, 3));
  geo.setIndex(idx);
  geo.computeVertexNormals();
  let m = mat(3, 0, skin).clone();
  m.uniforms.t = time;
  m.fragmentShader = fs
    .replace(
      "if(zone==3.){",
      `if(zone==3.){al=mix(vec3(.079,.162,.225),vec3(.629,.759,.771),1.-smoothstep(-.46,-.34,n.y+fb(local.xz*4.86)*.19));
 al*=.74+.39*fb(local.xz*7.9);
 if(local.x< -2.63&&local.y<-.073)al*=1.-.91*(1.-smoothstep(.009,.026,abs(local.x+3.12-1.58*local.z*local.z)));
 `,
    )
    .replace("vec3(.007,.054,.096)", "vec3(.031,.156,.218)")
    .replace(
      "den=.082;fog",
      "c+=al*vec3(.051,.21,.24)*a*.18+ice*rim*.081;den=.023;fog",
    );
  mesh(geo, m);
  function fin(p, col = skin) {
    let geo = new T.BufferGeometry();
    let a = p.flat();
    geo.setAttribute("position", new T.Float32BufferAttribute(a, 3));
    let id = [];
    for (let j = 2; j < p.length; j++) id.push(0, j - 1, j);
    geo.setIndex(id);
    geo.computeVertexNormals();
    mesh(geo, mat(3, 0, col));
  }
  fin([
    [-0.97, 0.59, 0],
    [-0.62, 1.24, 0],
    [-0.21, 1.68, 0],
    [-0.16, 1.57, 0],
    [-0.13, 1.14, 0],
    [0.17, 0.617, 0],
  ]);
  fin([
    [2.862, 0, 0],
    [2.48, 0.06, 0],
    [2.73, 0.24, 0],
    [3.06, 0.87, 0],
    [3.468, 1.39, 0],
    [3.86, 1.67, 0],
    [3.66, 1.25, 0],
    [3.691, 1.105, 0],
    [3.56, 1.078, 0],
    [3.29, 0.52, 0],
    [3.15, 0.082, 0],
    [3.17, -0.25, 0],
    [3.39, -0.71, 0],
    [3.68, -1.01, 0],
    [3.28, -0.866, 0],
    [2.88, -0.43, 0],
    [2.57, -0.06, 0],
  ]);
  fin([
    [1.73, 0.27, 0],
    [2.07, 0.62, 0],
    [2.31, 0.2, 0],
  ]);
  for (let s of sides) {
    fin(
      [
        [-1.66, -0.24, 0.49 * s],
        [-1.21, -0.37, 1.42 * s],
        [-0.53, -0.51, 2.18 * s],
        [-0.29, -0.58, 2.43 * s],
        [-0.23, -0.6, 2.43 * s],
        [-0.46, -0.49, 1.67 * s],
        [-0.44, -0.411, 1.03 * s],
        [-0.62, -0.246, 0.58 * s],
      ],
      0x7890a1,
    );
    fin([
      [0.65, -0.27, 0.33 * s],
      [1.61, -0.58, 0.86 * s],
      [1.39, -0.33, 0.24 * s],
    ]);
    orb(-2.834, -0.019, 0.586 * s, 0.093, 0.069, 0.059, 0x33404a, 0);
    dot(-2.84, -0.032, 0.62 * s, 0.044, 0x030919, 1);
    dot(-2.854, -0.024, 0.66 * s, 0.009, cream, 5);
    for (let j = 0; j < 5; j++) {
      let x = -2.238 + j * 0.126;
      bar(
        [x, 0.212, s * (0.659 + j * 0.012)],
        [x - 0.054, -0.1, s * (0.706 + j * 0.011)],
        0.017,
        black,
      );
      bar(
        [x - 0.054, -0.1, s * (0.706 + j * 0.011)],
        [x, -0.285, s * (0.629 + j * 0.013)],
        0.018,
        black,
      );
    }
  }
  let prev;
  for (let j = 0; j <= 32; j++) {
    let u = (j - 16) / 16,
      x = -3.122 + 0.541 * u * u,
      y = -0.306 + 0.029 * u * u,
      z = 0.552 * u;
    prev = [x, y, z];
  }
  flush();
  sh.traverse((o) => {
    if (!o.isMesh) return;
    let m = (o.material = o.material.clone());
    m.uniforms.t = time;
    m.vertexShader = vs
      .replace(
        "P=(modelMatrix",
        `p.z+=.032*(p.x+1.4)*(p.x+1.4)*sin(p.x*1.03-t*4.03);p.y+=.037*sin(p.x*1.08+t*2.5);P=(modelMatrix`,
      )
      .replace("varying vec3 P", "uniform float t;varying vec3 P");
  });
  actions.push((t) => {
    sh.position.set(
      0.13 - (t - 26.5) * 4.29,
      5.24 + 0.14 * cos(t * 3),
      -53.84 + 0.27 * (t - 26.5),
    );
    sh.rotation.y = 0.11;
    sh.rotation.z = 0.051;
    sh.rotation.x = 0.21 + 0.13 * cos(t * 2.9);
  });
}
function ocean() {
  G = sea;
  shell(
    14,
    -50,
    0,
    20,
    `
 float h=clamp(.17+P.y*.069,0.,1.);
 vec2 uv=P.xz/(1.+.14*P.y);
 float f=fb(uv*1.72+t*.26);
 float r=fb(vec2(P.x*1.23-P.y*.43+t*.362,P.z*.73));
 c=mix(vec3(.0006,.002,.021),vec3(.001,.274,.452),pow(h,2.61))*(.46+.8*r);
 c+=vec3(.075,.53,.74)*pow(h,6.)*pow(1.-abs(f-.51),21.);
 c+=vec3(.061,.32,.54)*pow(r,6.)*max(0.,h+.54);
 vec3 sun=normalize(vec3(-.21,.96,-.64));
 float spot=pow(max(0.,dot(D,sun)),19.);
 vec2 ang=vec2(atan(D.x+.21,D.y-.82),D.z);
 float beams=fb(ang*vec2(24.,1.4)+t*.11);
 c*=.53+.47*r;
 c+=vec3(.17,.95,1.)*pow(h,3.)*spot*(.4+beams*1.17);
 c+=vec3(.086,.46,.59)*pow(beams,4.)*pow(h,1.32);
 c+=vec3(.96,1.4,1.54)*pow(spot,5.)*(.46+.76*f);
 
 `,
  );
  portal(-60, 2.77, 3.52, 0x0d293e, 0x28efff);
  box(0, -0.151, -50, 4.52, 0.3, 20, 0x184256, 1);
  for (let i = 0; i < 34; i++)
    box(0, 0.01, -40.3 - i * 0.59, 4.19, 0.04, 0.573, 0x183043, 1);
  for (let s of sides) {
    for (let x of [1.64, 1.88])
      box(s * x, 0.044, -50, 0.037, 0.039, 20, 0x68edff, 4.36);
    box(2.19 * s, 0.15, -50, 0.25, 0.35, 20, iron, 1);
    for (let i = 0; i <= 20; i++)
      cyl(s * 2.11, 0.58, -40 - i, 0.029, 0.67, brass, 1);
    cyl(2.11 * s, 0.91, -50, 0.04, 20, brass, 1, pi / 2);
    for (let i = 0; i < 120; i++) {
      let x = rand(2.89, 8) * s,
        z = rand(-59.94, -40.05),
        y = rand(-2, 0.41),
        w = rand(0.36, 1.28);
      put(small, 0x194263, 0, x, y, z, w, w, w);
    }
  }
  reef();
  let glass = mesh(
    new T.CylinderGeometry(2.226, 2.226, 19.93, 80, 1, true, 0, Math.PI),
    shader(
      "varying vec3 P,N;void main(){P=(modelMatrix*vec4(position,1.)).xyz;N=mat3(modelMatrix)*normal;gl_Position=projectionMatrix*viewMatrix*vec4(P,1.);}",
      `varying vec3 P,N;uniform float t;
 ${grain}
 void main(){vec3 v=normalize(cameraPosition-P);vec3 refl=reflect(v,normalize(N));float rim=pow(1.-abs(dot(v,normalize(N))),3.);
 float wave=noise(P.xz*1.78+t*.17);float f=pow(abs(dot(refl,normalize(vec3(.39,.92,-.24)))),25.);
 float l=pow(1.-abs(sin(P.y*3.1+P.x*.37+wave*.083)),21.);
 gl_FragColor=vec4(vec3(.16,.77,.94)*(.12*rim+.085*f+.033*l),1.);}`,
      {},
      {
        transparent: true,
        side: T.DoubleSide,
        depthWrite: false,
        blending: T.AdditiveBlending,
      },
    ),
    0,
    1.1,
    -50,
  );
  glass.rotation.set(Math.PI / 2, -Math.PI / 2, 0);
  for (let z of [-40, -43.5, -47, -50, -56.5, -60]) {
    ring(0, 1.1, z, 2.241, 0.054, iron, 1, 0, 0, 0, pi);
    for (let j = 0; j < 31; j++) {
      let a = (j * pi) / 30;
      dot(2.218 * cos(a), 1.1 + 2.218 * sin(a), z + 0.069, 0.026, brass, 1);
    }
    for (let s of sides) {
      box(2.24 * s, 0.517, z, 0.159, 1.12, 0.148, 0x112534, 1);
      for (let j = 0; j < 3; j++)
        cyl(2.24 * s, 0.95 + 0.06 * j, z, 0.141 - 0.024 * j, 0.042, brass, 1);
    }
    for (let s of sides) {
      box(s * 2.24, 0.56, z, 0.14, 1.16, 0.146, iron, 1);
      ring(0, 1.1, z + 0.08 * s, 2.241, 0.009, 0x62fcff, 4.27, 0, 0, 0, pi);
    }
  }
  shoals();
  G = sea;
  particles(
    array(720, () => [
      rand(-6, 6),
      rand(0, 8),
      rand(-59.89, -40.1),
      rand(0.016, 0.087),
      0x6acfff,
      0.52,
    ]),
    4,
  );
  particles(
    array(1360, () => [
      rand(-8, 8),
      rand(0, 10),
      rand(-60, -40),
      rand(0.025, 0.12),
      0x73ffff,
      0.48,
    ]),
    1,
  );
  shark();
}
ocean();
function clockface() {
  const y = 10.4,
    z = -79.48;
  let window = shader(
    `
 varying vec2 uv0;void main(){uv0=position.xy;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}
 `,
    `varying vec2 uv0;${grain}
 void main(){
 vec2 p=uv0;float r=length(p);float a=atan(p.y,p.x);
 vec2 f=r*vec2(cos(mod(a+.261799,.523598)-.261799),sin(mod(a+.261799,.523598)-.261799));
 float d=length(f-vec2(1.47,.0));
 float d1=abs(length(vec2(f.x-1.16,abs(f.y)+.79))-1.02);
 float d2=abs(length(f-vec2(2.07,0.))-.387);
 float line=min(min(min(d1,d2),abs(r-1.72)),abs(r-2.56));
 line=min(line,min(abs(r-1.23),abs(r-.78)));
 float glass=fb(p*8.46);
 vec3 col=mix(vec3(.022,.095,.46),vec3(.11,.76,1.09),.5+.5*cos(24.*a+1.3*sin(13.*r)));
 if(r<1.26||d2<.053||d1<.066||abs(r-2.58)<.08)col=vec3(1.,.51,.115);
 if(d2<.13&&r>2.12)col=vec3(.39,.097,.36);
 if(r<.75)col=vec3(.019,.046,.09);
 col*=.51+1.72*glass*glass;
 col*=smoothstep(.007,.027,line)*(.34+.66*smoothstep(.04,.18,abs(sin(a*12.))));
 gl_FragColor=vec4(col,1.);}`,
  );
  mesh(new T.CircleGeometry(2.72, 128), window, 0, y, z);
  for (let r of [0.166, 0.73, 0.789, 1.22, 1.29, 1.71, 2.52, 2.67, 2.79, 2.91])
    ring(0, y, z + 0.08, r, r > 2.6 ? 0.054 : 0.021, brass, 1);
  for (let i = 0; i < 60; i++) {
    let a = (i * tau) / 60;
    box(
      2.39 * cos(a),
      y + 2.39 * sin(a),
      z + 0.11,
      i % 5 ? 0.092 : 0.287,
      0.044,
      0.061,
      brass,
      1,
      0,
      0,
      a,
    );
    if (i % 5 === 0) {
      ring(1.996 * cos(a), y + 1.996 * sin(a), z + 0.1, 0.298, 0.029, brass, 1);
      dot(2.811 * cos(a), y + 2.811 * sin(a), z + 0.12, 0.084, cream, 5);
      bar(
        [0.69 * cos(a), y + 0.69 * sin(a), z + 0.061],
        [2.65 * cos(a), y + 2.65 * sin(a), z + 0.061],
        0.017,
        brass,
        1,
      );
    }
  }
  for (let i = 0; i < 2; i++) {
    let g = region(4, lib);
    G = g;
    g.position.set(0, y, z + 0.23 + i * 0.1);
    let r = i ? 2.16 : 1.55;
    bar([-0.4, 0, 0], [r, 0, 0], 0.053, black, 1);
    ring(0.77 * r, 0, 0, 0.131, 0.036, brass, 1);
    cone(r, 0, 0, 0.111, 0.49, brass, 1, 0, 0, -pi / 2);
    actions.push(
      (t) =>
        (g.rotation.z = (i ? -0.65 : 2.03) - (t - 33) * (i ? 0.439 : 0.055)),
    );
  }
  G = lib;
  dot(0, y, z + 0.44, 0.178, brass, 1);
  particles([[0, y, z + 0.7, 10.8, 0x428cff, 0.41]]);
  for (let j = 0; j < 2; j++) {
    let a = j ? 13.42 : 3.26,
      b = j ? 20.62 : 7.41;
    for (let s of [-2, -1, 0, 1, 2]) {
      let h = b - a - 0.12 * abs(s);
      let x = s * 1.07;
      box(x, a + h * 0.5, z - 0.11, 0.83, h, 0.21, 0x1c2840, 1);
      for (let k = 0; k < 8; k++) {
        let u = x + (k - 3.5) * 0.11;
        box(
          u,
          a + h * 0.5,
          z + 0.02,
          0.055,
          h * 0.97,
          0.054,
          k % 3 === 0 ? 0x286fa8 : 0x153b60,
          k % 3 === 0 ? 4.28 : 4,
        );
      }
      for (let u of sides) {
        cyl(x + u * 0.48, a + h * 0.5, z + 0.11, 0.059, h, brass, 1);
        for (let k = 0; k < 7; k++)
          box(x, a + (h * k) / 7, z + 0.09, 0.951, 0.047, 0.07, brass, 1);
      }
    }
  }
  for (let j = 0; j < 6; j++) {
    let h = j * 3;
    for (let s of sides)
      for (let k = 0; k < 8; k++) {
        let z = -61.25 - k * 2.5;
        for (let a of [-1, 1]) {
          let x = 2.78 * s;
          for (let i = 0; i < 9; i++) {
            let b = (i / 9) * pi * 0.49,
              c = ((i + 1) / 9) * pi * 0.49;
            bar(
              [x, h + 1.67 + 1.04 * sin(b), z + a * 1.16 * cos(b)],
              [x, h + 1.67 + 1.04 * sin(c), z + a * 1.16 * cos(c)],
              0.046,
              brass,
              1,
            );
          }
        }
        box(s * 2.784, h + 2.73, z, 0.26, 0.092, 2.5, walnut, 2);
      }
  }
}
const flame = lathe(
  [
    [0, 0],
    [0.019, 0.005],
    [0.032, 0.03],
    [0.033, 0.049],
    [0.019, 0.093],
    [0.012, 0.122],
    [0.004, 0.146],
    [0, 0.18],
  ],
  12,
);
function candle(x, y, z, h, gl) {
  cyl(x, y - h * 0.5, z, 0.039, h, 0xffcb8d, 2.87);
  cyl(x, y + 0.017, z, 0.004, 0.046, black);
  for (let j = 0; j < 5; j++) {
    let a = 1.2566 * j,
      h0 = rand(0.018, 0.09);
    put(
      small,
      0xffcb8d,
      2.87,
      x + 0.037 * cos(a),
      y - h0 / 2,
      z + 0.037 * sin(a),
      0.008,
      h0 * 0.62,
      0.008,
    );
  }
  put(
    flame,
    0xffaa43,
    11,
    x,
    y + 0.027,
    z,
    0.77,
    0.82,
    0.77,
    0,
    0,
    0.086 * sin(z * 57),
  );
  gl.push([x, y + 0.093, z, 1.364, 0xff872b, 1.09]);
}
const paper = new T.PlaneGeometry(1, 1, 14, 2);
{
  let p = paper.attributes.position;
  for (let j = 0; j < p.count; j++) {
    let a = p.getX(j) + 0.5,
      b = p.getY(j);
    p.setXYZ(j, 0.413 * a, 0.043 * sin(3.9 * a) + 0.038 * a, 0.54 * b);
  }
  paper.computeVertexNormals();
}
function pages(s, c) {
  let inner = region(4, G),
    outer = G;
  G = inner;
  box(0.213, -0.026, 0, 0.441, 0.036, 0.591, c, 2);
  for (let k = 0; k < 6; k++)
    put(paper, 0xf5dfb3, 2.91, 0, k * 0.008, 0, 1, 1, 1, 0, 0, k * 0.009);
  for (let a of sides) {
    box(0.216, -0.047, a * 0.239, 0.346, 0.005, 0.012, brass, 1);
    box(0.216 + a * 0.168, -0.047, 0, 0.012, 0.005, 0.486, brass, 1);
  }
  ring(0.216, -0.051, 0, 0.089, 0.009, brass, 1, pi / 2);
  box(0.216, -0.052, 0, 0.088, 0.007, 0.088, brass, 1, 0, pi / 4);
  inner.scale.x = s;
  G = outer;
}

function library() {
  G = lib;
  portal(-80, 3.86, 23, walnut, warm);
  let binding = [
    0x8c1a17, 0x236e64, 0xa45521, 0x482525, 0x512446, 0x304967, 0x743121,
    0x143948, 0x996c49, 0x42161d,
  ];
  box(0, -0.106, -70, 7.6, 0.21, 20, walnut, 2);
  box(0, 0.01, -70, 2.17, 0.026, 20, velvet);
  for (let s of sides)
    for (let a of [0.9, 1.02])
      box(a * s, 0.026, -70, 0.026, 0.014, 20, brass, 1);
  for (let j = 0; j < 10; j++) {
    let z = -61 - 2 * j;
    for (let k of sides)
      for (let f of sides)
        box(
          k * 0.204,
          0.031,
          z + f * 0.204,
          0.588,
          0.008,
          0.024,
          brass,
          1,
          0,
          (f * k * pi) / 4,
        );
    ring(0, 0.036, z, 0.188, 0.009, brass, 1, pi / 2);
  }
  for (let s of sides) {
    box(3.66 * s, 11, -70, 0.34, 22, 20, walnut, 2);
    for (let i = 0; i < 7; i++) {
      let y = i * 3;
      box(s * 3.06, y, -70, 0.94, 0.18, 20, walnut, 2);
      for (let a of [-0.087, 0.102])
        box(s * 2.59, y + a, -70, 0.092, 0.057, 20, brass, 1);
      if (i > 0) {
        cyl(s * 2.658, y + 0.72, -70, 0.044, 20, brass, 1, pi / 2);
        for (let j = 0; j < 72; j++)
          cyl(s * 2.658, y + 0.366, -60.12 - j * 0.277, 0.021, 0.73, walnut, 1);
      }
      for (let k = 0; k < 6; k++) {
        let Y = y + 0.12 + k * 0.476;
        box(3.275 * s, Y, -70, 0.525, 0.054, 20, wood, 2);
        for (let z = -60.22; z > -79.85;) {
          let w = rand(0.074, 0.21),
            h = rand(0.283, 0.435),
            X = s * rand(3.206, 3.286);
          box(X, Y + 0.029 + h * 0.5, z, 0.341, h, w - 0.006, pick(binding));
          if (rand() < 0.69)
            for (let a of [0.2, 0.78])
              box(
                X - s * 0.172,
                Y + 0.03 + h * a,
                z,
                0.009,
                0.012,
                w * 0.96,
                brass,
                1,
              );
          z -= w + 0.012;
        }
      }
    }
    for (let j = 0; j <= 8; j++) {
      let z = -60 - 2.5 * j;
      box(3.02 * s, 10.5, z, 0.209, 21, 0.177, walnut, 2);
      cyl(2.909 * s, 10.5, z, 0.044, 21, brass, 1);
      for (let i = 0; i < 7; i++) {
        let y = i * 3;
        for (let k = 0; k < 3; k++)
          box(
            3.01 * s,
            y + 0.125 + k * 0.088,
            z,
            0.37 - 0.071 * k,
            0.06,
            0.36 - k * 0.068,
            brass,
            1,
          );
      }
    }
    for (let i = 0; i < 3; i++) {
      let z = -63 - 6 * i;
      for (let f of sides)
        bar(
          [s * 2.19, 0, z + f * 0.34],
          [s * 2.97, 6.42, z + f * 0.34],
          0.048,
          wood,
          2,
        );
      for (let j = 0; j < 18; j++)
        cyl(
          s * (2.19 + 0.041 * j),
          0.34 * j,
          z,
          0.037,
          0.713,
          brass,
          1,
          pi / 2,
        );
    }
  }
  for (let j = 0; j <= 8; j++) {
    let z = -60 - 2.5 * j;
    ring(0, 18.3, z, 3, 0.13, walnut, 2, 0, 0, 0, pi);
    ring(0, 18.3, z, 2.82, 0.047, brass, 1, 0, 0, 0, pi);
  }
  shell(3.05, -70, 18.3, 20, `c=vec3(.069,.173,.314)*(.27+1.44*fb(P.xz*1.6));`);
  for (let i = 0; i < 8; i++) {
    let bunch = region(4, lib);
    G = bunch;
    let gl = [];
    for (let j = 0; j < 35; j++) {
      let y = rand(1.11, 18.95),
        z = rand(-79.34, -60.51),
        x = rand(1.53, 2.44) * pick(sides);
      if (y > 12.1) x = rand(-2.39, 2.39);
      let h = rand(0.14, 0.46);
      candle(x, y, z, h, gl);
    }
    particles(gl);
    actions.push((t) => {
      bunch.position.y = 0.206 * sin(t * 1.52 + i);
      bunch.position.x = 0.083 * sin(t + i * 4.52);
    });
  }
  for (let j = 0; j < 23; j++) {
    let f = region(4, lib),
      p = rand(0, tau),
      y = rand(1.8, 13.8),
      z = rand(-78.4, -61.61),
      c = pick(binding);
    let wings = [];
    for (let s of sides) {
      G = region(4, f);
      wings.push(G);
      pages(s, c);
    }
    actions.push((t) => {
      let a = p + t * 0.72,
        r = 1.79;
      f.position.set(r * cos(a), y + 0.52 * sin(2 * a), z + 1.2 * sin(a));
      f.rotation.set(0.51 * sin(a), -a, 0.63 * cos(a));
      if (
        abs(f.position.z - cam.position.z) < 1.9 &&
        abs(f.position.y - cam.position.y) < 2.6
      ) {
        let b =
          sm((1.9 - abs(f.position.z - cam.position.z)) / 1.68) *
          sm((2.6 - abs(f.position.y - cam.position.y)) / 1.28);
        f.position.x = mix(f.position.x, 2.21 * (cos(p) > 0 ? 1 : -1), b);
      }
      wings.forEach(
        (g, i) => (g.rotation.z = (i * 2 - 1) * (0.46 + 0.41 * sin(5 * t + p))),
      );
    });
  }
  G = lib;
  particles(
    array(1800, () => [
      rand(-3, 3),
      rand(0.2, 17),
      rand(-79.98, -60.1),
      rand(0.029, 0.122),
      warm,
      0.81,
    ]),
    1,
  );
  clockface();
}
library();
function machine() {
  for (let i = 0; i < 5; i++) {
    let w = region(5, obs);
    G = w;
    let r = [1.41, 1.12, 0.924, 0.39, 0.45][i];
    w.position.set(0, [0.187, 0.387, 0.521, 1.31, 1.49][i], -90);
    let k = i < 3 ? 88 : 36;
    for (let j = 0; j < k; j++) {
      let a = (tau * j) / k;
      box(r * cos(a), 0, r * sin(a), 0.068, 0.064, 0.045, brass, 1, 0, -a);
      if (j % 4 === 0)
        dot((r - 0.071) * cos(a), 0.043, (r - 0.071) * sin(a), 0.015, brass, 1);
    }
    for (let s of sides)
      ring(0, 0.041 * s, 0, r - 0.036, 0.012, brass, 1, pi / 2);
    ring(0, 0, 0, r - 0.053, 0.049, 0xc99656, 1, pi / 2);
    actions.push((t) => (w.rotation.y = ((i % 2 ? 1 : -1) * t * 0.36) / r));
  }
  G = obs;
  for (let j = 0; j < 14; j++) {
    let a = (j * tau) / 14;
    cyl(0.25 * cos(a), 1.032, -90 + 0.25 * sin(a), 0.029, 0.926, brass, 1);
  }
  for (let i = 0; i < 32; i++) {
    let a = ((i + 0.5) * tau) / 32;
    let u = 4.14 * cos(a),
      z = -90 + 4.14 * sin(a);
    cyl(u, 0.123, z, 0.081, 0.235, brass, 1);
    dot(u, 0.273, z, 0.046, cream, 6);
  }
}
function globe(j, r, p) {
  let pm = mat(5, 0, 0xffffff).clone();
  pm.uniforms.t = time;
  pm.fragmentShader = fs
    .replace(
      "if(zone==5.){",
      `if(zone==5.){
 vec3 L=normalize(local);float stripe=L.y;
 float w=fb(vec2(L.z*3.+L.x*4.,L.y*5.));
 float grain=fb(vec2(L.x*5.-L.z*2.,stripe*28.+w*1.72));
 vec3 tanColor=vec3(.93,.65,.345);
 float rings=.36+.55*grain+.31*sin(32.*stripe+3.*w)+.07*sin(158.*stripe);
 al=mix(vec3(.171,.052,.025),tanColor,smoothstep(.04,.91,rings));
 if(${j}==0)al=vec3(.35,.29,.26)*(.37+grain);
 if(${j}==1)al=vec3(.881,.58,.23)*(.25+.75*grain);
 if(${j}==2){
 float land=fb(vec2(L.x+L.z,L.y)*5.+.68*w);
 al=mix(vec3(.022,.14,.38),vec3(.36,.44,.173),smoothstep(.48,.53,land));
 al=mix(al,vec3(.89,.97,1.),smoothstep(.57,.74,w*.39+grain*.61));}
 if(${j}==3)al=vec3(.88,.183,.042)*(.28+w);
 if(${j}==5)al=mix(vec3(.642,.39,.206),vec3(1.,.817,.49),rings);
 if(${j}==6)al=vec3(.116,.672,.713)*(.51+.47*grain);
 if(${j}==7)al=vec3(.081,.208,.74)*(.48+.62*grain);
 rough=.52;`,
    )
    .replace(
      "c+=rim*vec3(.047,.018,.1);",
      "c+=rim*vec3(.086,.192,.343)+.109*al;",
    );
  let planet = mesh(new T.SphereGeometry(p, 56, 36), pm, r, 0, 0);
  actions.push((t) => (planet.rotation.y = t * 0.27));
}

function observatory() {
  G = obs;
  let space = shell(
    5.15,
    -90,
    1.14,
    20,
    `
 vec2 u=vec2(atan(P.y-1.14,P.x)*5.,P.z+90.);
 float f=fb(u*.6+t*.026);float a=fb(u*2.35-t*.06);
 float p=fb(u*vec2(.7,1.52)+f*1.31);
 float f1=fb(u*3.1+p*2.68);
 float w=exp(-abs(u.y+.417*u.x-4.9+f*2.2)*.62);
 c=vec3(.0009,.002,.013)+pow(f,5.)*vec3(.067,.041,.197);
 c+=vec3(.077,.125,.519)*w*(.36+1.6*f1)*a;
 c+=w*vec3(.82,.22,.215)*pow(p,3.)+pow(w,3.)*vec3(.77,.43,.33)*pow(f1,4.);
 c*=.14+smoothstep(.2,.48,f1);
 
 vec2 v=u*58.; c+=step(.987,hash(floor(v)))*max(0.,1.-length(fract(v)-.5)*2.)*(.46+2.56*hash(floor(v)*.23));
 `,
  );
  function clip(m) {
    m.fragmentShader = m.fragmentShader.replace(
      "void main(){",
      `void main(){if(cameraPosition.y>0.&&cameraPosition.z< -100.){
 vec3 I=mix(cameraPosition,P,(-100.-cameraPosition.z)/(P.z-cameraPosition.z));
 if(abs(I.x)>.86||I.y<0.||length(vec2(I.x,max(0.,I.y-1.88)))>.86)discard;}`,
    );
  }
  clip(space.material);
  vault(4.99, 1.12, -90, 5, 0x765030);
  let floor = mesh(
    new T.PlaneGeometry(10.06, 20),
    shader(
      `varying vec3 P;void main(){P=(modelMatrix*vec4(position,1.)).xyz;gl_Position=projectionMatrix*viewMatrix*vec4(P,1.);}`,
      `varying vec3 P;uniform sampler2D mirror;uniform vec2 res;${grain}
 void main(){
 if(cameraPosition.y>0.&&cameraPosition.z< -100.){
 vec3 I=mix(cameraPosition,P,(-100.-cameraPosition.z)/(P.z-cameraPosition.z));
 if(abs(I.x)>.86||I.y<0.||length(vec2(I.x,max(0.,I.y-1.88)))>.86)discard;}
 vec2 q=gl_FragCoord.xy/res;
 float r=fb(P.xz*12.);
 vec3 ref=texture2D(mirror,vec2(q.x,1.-q.y)+.0018*(r-.5)).rgb;
 float l=length(P.xz-vec2(0,-90));
 vec3 c=vec3(.003,.005,.014)*(.76+1.28*r)+min(ref,vec3(2.1))*.31*smoothstep(1.05,2.,l);
 gl_FragColor=vec4(c,1.);}`,
      {
        mirror: { value: mirror.texture },
        res: { value: new T.Vector2(W, H) },
      },
    ),
    0,
    -0.007,
    -90,
  );
  floor.rotation.x = -pi / 2;
  reflector = floor;
  for (let i = 0; i < 16; i++) {
    let a = (i * pi) / 8;
    bar(
      [0, 0.004, -90],
      [4.92 * cos(a), 0.004, -90 + 4.92 * sin(a)],
      0.014,
      brass,
      1,
    );
    let r = i * 0.228 + 0.94;
    ring(0, 0.01, -90, r, 0.006, brass, 1, pi / 2);
  }
  for (let i = 0; i < 120; i++) {
    let a = (tau * i) / 120;
    box(
      3.388 * sin(a),
      0.024,
      -90 + 3.388 * cos(a),
      0.034,
      0.03,
      i % 5 ? 0.139 : 0.362,
      cream,
      4.24,
      0,
      a,
    );
  }
  let back = region(5, obs);
  G = back;
  portal(-100, 5.2, 6.32, 0x231e49, 0x846dff);
  actions.push((t) => (back.visible = t < 45));
  G = obs;
  portal(-80.24, 5.26, 6.32, 0x241949, warm);
  let cap = region(5, obs);
  G = cap;
  box(0, 1.48, -80.07, 1.8, 3, 0.06, 0x251a46);
  actions.push((t) => (cap.visible = t > 40));
  G = obs;
  for (let [r, y, h, c] of [
    [1.38, 0.096, 0.19, brass],
    [1.22, 0.246, 0.18, black],
    [1.12, 0.353, 0.054, brass],
    [0.87, 0.44, 0.139, brass],
    [0.65, 0.549, 0.11, iron],
    [0.49, 0.62, 0.06, brass],
    [0.241, 1.38, 1.57, brass],
  ])
    cyl(0, y, -90, r, h, c, 1);
  machine();
  let sun = mesh(
    new T.SphereGeometry(0.594, 64, 48),
    mat(5, 10, 0xffaa26),
    0,
    2.32,
    -90,
  );
  ring(0, 2.32, -90, 0.88, 0.028, brass, 1, 0.2, 0, 0);
  ring(0, 2.32, -90, 0.989, 0.017, cream, 4.4, 0, pi / 2, 0.27);
  particles([
    [0, 2.32, -90, 6.8, 0xff8427, 1.79],
    [0, 2.32, -90, 3.8, 0xffbe24, 1.61],
  ]);
  let radii = [0.841, 1.074, 1.349, 1.573, 1.897, 2.281, 2.579, 2.82];
  radii.forEach((r, j) => {
    let a = j * 2.399,
      p = [0.067, 0.109, 0.154, 0.102, 0.308, 0.248, 0.142, 0.162][j],
      c = [
        brass,
        0xef9946,
        0x379be6,
        0xe7411a,
        0xffb462,
        0xffcf84,
        0x39bfce,
        0x5d75ff,
      ][j];
    let tilt = region(5, obs);
    tilt.position.set(0, 2.32, -90);
    tilt.rotation.set(0.19 * sin(a), 0, 0.22 * cos(a));
    G = tilt;
    ring(0, 0, 0, r, 0.0074, brass, 1, pi / 2);
    let planet = region(5, tilt);
    G = planet;
    globe(j, r, p);
    cyl(r, -p * 0.71, 0, p * 0.245, p * 0.84, brass, 1);
    if (j === 5)
      for (let k = 0; k < 17; k++)
        if (k !== 10 && k !== 11)
          ring(
            r,
            0,
            0,
            p * (1.31 + k * 0.052),
            0.0052,
            k % 2 ? brass : cream,
            k % 2 ? 1 : 4.11,
            1.18,
            0.4,
            0.24,
          );
    if (j === 2) {
      ring(r, 0, 0, 0.279, 0.006, brass, 1, pi / 2);
      dot(r, 0, 0.28, 0.044, cream, 4.41);
    }
    if (j < 5) {
      bar(
        [0, -1.47 + 0.079 * j, 0],
        [r, -1.47 + 0.079 * j, 0],
        0.024,
        brass,
        1,
      );
      cyl(r, -0.735 + j * 0.0395, 0, 0.017, 1.47 - j * 0.079, brass, 1);
      dot(r, -1.47 + 0.079 * j, 0, 0.062, brass, 1);
    }
    actions.push(
      (t) => (planet.rotation.y = a + (t - 40) * (0.304 + 1.18 / (j + 1))),
    );
  });
  G = obs;
  let gal = region(5, obs);
  G = gal;
  let stars = array(16200, (j) => {
    let r = rand() ** 1.36,
      a =
        r * 6.96 +
        (j % 2) * pi +
        rand(-0.39, 0.39) +
        rand(-0.087, 0.087) / (r + 0.084);
    return [
      r * cos(a) * 1.61,
      rand(-1, 1) * (0.113 - 0.065 * r),
      r * sin(a) * 1.61,
      rand(0.017, 0.046),
      r < 0.18 ? cream : pick([0x8bc4ff, 0xfb71d3, 0xcf99ff, 0x6daaff]),
      rand(0.52, 3.45),
    ];
  });
  particles(stars);
  particles([
    [0, 0, 0, 2.91, 0x9861ff, 2.61],
    [0, 0, 0, 1.04, cream, 3.82],
  ]);
  actions.push((t) => {
    let a = (t - 41) * 0.54;
    gal.position.set(
      1.75 + 0.39 * cos(a),
      3.76 + 0.18 * cos(t),
      -89.49 + sin(a) * 1.91,
    );
    gal.rotation.set(0.77, -sm((t - 38.4) / 5.28) * pi, 0.26, "YXZ");
    gal.rotateY(0.55 * t);
  });
  G = obs;
  particles(
    array(2300, () => [
      rand(-4.3, 4.3),
      rand(0.12, 5.4),
      rand(-99.85, -80.49),
      rand(0.023, 0.126),
      pick([cream, 0x7d91ff, 0xe9a1ff]),
      0.7,
    ]),
    1,
  );
  for (let [id, m] of materials) if (id.startsWith("5_")) clip(m);
  obs.traverse((o) => {
    if (
      o.isMesh &&
      o.material.fragmentShader.includes("zone==5") &&
      !o.material.fragmentShader.includes("vec3 I=")
    )
      clip(o.material);
  });
  G = train;
  let rear = region(0, train);
  G = rear;
  portal(-100, 2.23, 3.06, 0x28234a, 0xff4218);
  for (let s of sides) {
    for (let a of [0.24, 0.36, 2.87, 2.97])
      box(s * 1.711, a, -100.132, 0.96, 0.04, 0.05, brass, 1);
    box(2.093 * s, 1.58, -100.141, 0.053, 2.67, 0.08, brass, 1);
    cyl(1.58 * s, -0.376, -100.32, 0.19, 0.41, iron, 1, pi / 2);
    orb(1.56 * s, 0.69, -100.16, 0.132, 0.132, 0.144, 0xff2103, 12);
    for (let y of [0.27, 0.94, 2.38, 2.77]) {
      box(s * 1.63, y, -100.18, 0.79, 0.023, 0.023, brass, 1);
    }
    for (let x of [1.207, 2.041])
      box(s * x, 1.52, -100.191, 0.019, 2.47, 0.038, brass, 1);
    for (let i = 0; i < 20; i++) {
      let a = (i * tau) / 20;
      dot(
        s * 1.56 + 0.19 * cos(a),
        0.69 + 0.19 * sin(a),
        -100.202,
        0.013,
        brass,
        1,
      );
    }
    ring(1.56 * s, 0.69, -100.229, 0.158, 0.024, brass, 1);
    for (let u of sides) {
      let x = s * 1.53 + u * 0.181;
      bar([x, 1.33, -100.364], [x, 1.89, -100.364], 0.013, brass, 1);
    }
    for (let a = 0; a < 5; a++)
      cyl(s * 1.564, 1.34 + 0.121 * a, -100.331, 0.112, 0.009, brass, 1);
    box(1.567 * s, 0.051, -100.26, 1.127, 0.11, 0.284, iron, 1);
    for (let i = 0; i < 14; i++)
      dot(s * 2.15, 0.22 + i * 0.187, -100.15, 0.021, brass, 1);
  }
  particles(sides.map((s) => [1.56 * s, 0.69, -100.42, 1.93, 0xff2404, 2.58]));
  actions.push((t) => (rear.visible = t > 44.82 || t < 6));
}
observatory();
actions.push((t) => {
  ext.visible = t < 16 || t > 42;
  bridge.visible = t < 16 || t > 42;
  train.visible = t < 15 || t > 45.04;
  dine.visible = t < 22.6;
  wild.visible = t > 6.8 && t < 30.2;
  sea.visible = t > 8 && t < 37.6;
  lib.visible = t > 15.5 && t < 40;
  obs.visible = t > 21.5;
});
flush();
window.renderFrame = (t, s) => {
  draw(t, s);
  return R.domElement.toDataURL("image/jpeg", 0.991).split(",")[1];
};
obs.traverse((o) => {
  if (o.isMesh && !o.material.fragmentShader.includes("vec3 I="))
    o.material.fragmentShader = o.material.fragmentShader.replace(
      "void main(){",
      `void main(){if(cameraPosition.y>0.&&cameraPosition.z< -100.){
 vec3 I=mix(cameraPosition,P,(-100.-cameraPosition.z)/(P.z-cameraPosition.z));
 if(abs(I.x)>.86||I.y<0.||length(vec2(I.x,max(0.,I.y-1.88)))>.86)discard;}`,
    );
  if (o.isPoints)
    o.material.vertexShader = o.material.vertexShader.replace(
      "float px=",
      `if(cameraPosition.y>0.&&cameraPosition.z< -100.){
 vec3 pp=(modelMatrix*vec4(p,1.)).xyz;
 vec3 I=mix(cameraPosition,pp,(-100.-cameraPosition.z)/(pp.z-cameraPosition.z));
 if(abs(I.x)>.845||I.y<0.||length(vec2(I.x,max(0.,I.y-1.88)))>.84)gl_Position=vec4(3,3,3,1);}
 float px=`,
    );
});
for (let [id, m] of materials)
  if (id.startsWith("0_"))
    m.fragmentShader = m.fragmentShader.replace(
      "void main(){",
      `void main(){if(cameraPosition.z< -100.&&P.z> -99.97){
 vec3 I=mix(cameraPosition,P,(-100.-cameraPosition.z)/(P.z-cameraPosition.z));
 if(abs(I.x)<.86&&I.y>0.&&length(vec2(I.x,max(0.,I.y-1.88)))<.86)discard;}`,
    );
