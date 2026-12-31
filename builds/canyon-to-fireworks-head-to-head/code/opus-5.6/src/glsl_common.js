// Shared GLSL: random numbers, camera rays, atmosphere
export const HEAD = `precision highp float; precision highp int; precision highp sampler2D; precision highp sampler3D; precision highp sampler2DArray; precision highp samplerCube;
#define PI 3.14159265
#define sat(x) clamp(x,0.,1.)
float h11(float p){p=fract(p*.1031);p*=p+33.33;p*=p+p;return fract(p);}
float h12(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
vec2 h22(vec2 p){vec3 q=fract(vec3(p.xyx)*vec3(.1031,.1030,.0973));q+=dot(q,q.yzx+33.33);return fract((q.xx+q.yz)*q.zy);}
float h13(vec3 p){p=fract(p*.1031);p+=dot(p,p.zyx+31.32);return fract((p.x+p.y)*p.z);}
vec3 h33(vec3 p){p=fract(p*vec3(.1031,.1030,.0973));p+=dot(p,p.yxz+33.33);return fract((p.xxy+p.yxx)*p.zyx);}
float vn2(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h12(i),h12(i+vec2(1,0)),f.x),mix(h12(i+vec2(0,1)),h12(i+vec2(1,1)),f.x),f.y);}
float remap(float x,float a,float b,float c,float d){return c+(d-c)*(x-a)/(b-a);}
float lum(vec3 c){return dot(c,vec3(.2126,.7152,.0722));}
`;
export const CAM = `
uniform vec3 uPA,uPB; uniform mat3 uMA,uMB; uniform vec2 uTan,uRes,uJit; uniform float uI,uN; uniform sampler2D uBlue;
uniform vec2 uBo;
vec2 blue(ivec2 p){return fract(texelFetch(uBlue,(p+ivec2(uBo))&63,0).xy+uI*vec2(.61803399,.75487767));}
#ifdef PANO
void camRay(vec2 px,float tau,out vec3 ro,out vec3 rd){ vec2 u=px/vec2(256.,128.); float az=(u.x-.5)*2.*PI,y=u.y*2.-1.; y=sign(y)*y*y; float c=sqrt(1.-y*y); rd=vec3(sin(az)*c,y,-cos(az)*c); ro=uPA; }
#elif defined(ENV)
void camRay(vec2 px,float tau,out vec3 ro,out vec3 rd){ vec2 p=px/192.*2.-1.; vec3 d=vec3(p.x,1.-abs(p.x)-abs(p.y),p.y); if(d.y<0.)d.xz=(1.-abs(d.zx))*vec2(d.x<0.?-1.:1.,d.z<0.?-1.:1.); rd=normalize(d); ro=uPA; }
#else
// each pixel of each sub-frame gets its own moment inside the open shutter
void camRay(vec2 px,float tau,out vec3 ro,out vec3 rd){ vec2 n=((px+uJit)/uRes*2.-1.)*uTan; mat3 M=mat3(mix(uMA[0],uMB[0],tau),mix(uMA[1],uMB[1],tau),mix(uMA[2],uMB[2],tau)); ro=mix(uPA,uPB,tau); rd=normalize(M*vec3(n,1.)); }
#endif
float shutterTime(ivec2 p){return (uI+blue(p).x)/uN;}
`;
// Hillaire 2020 atmosphere, kilometres
export const ATM = `
const float Rg=6371.,Rt=6471.; const vec3 rayS=vec3(5.802,13.558,33.1)*1e-3; const vec3 ozA=vec3(.650,1.881,.085)*1e-3; uniform float uMie;
void media(float h,out vec3 r,out float m,out vec3 ext){ h=max(h,0.); r=rayS*exp(-h/8.); m=uMie*3.996e-3*exp(-h/1.2); ext=r+m*1.11+ozA*max(0.,1.-abs(h-25.)/15.); }
const float HH=sqrt(Rt*Rt-Rg*Rg);
vec2 trUV(float h,float mu){ float r=Rg+max(h,0.); float rho=sqrt(max(0.,(r-Rg)*(r+Rg))); float d=max(0.,-r*mu+sqrt(max(0.,r*r*(mu*mu-1.)+Rt*Rt))); float a=Rt-r,b=rho+HH; return vec2(clamp((d-a)/(b-a),0.,1.),rho/HH); }
`;
export const ATMU = ATM + `
uniform sampler2D tTr,tMs; uniform vec3 uSun,uSunE,uSunT; uniform float uPh;       // uPh: height of the world origin above the ground, km
vec3 transm(float h,float mu){ float r=Rg+h; float mh=-sqrt(max(0.,1.-(Rg/r)*(Rg/r))); if(h>99.9) { float b=-r*mu; float c=(h-100.)*(r+Rt); float dd=b*b-c; if(mu>0.||dd<0.) return vec3(1.); float t=b-sqrt(dd); float r2=Rt; float mu2=(r*mu+t)/r2; float rm=sqrt(max(0.,r*r-b*b)); return textureLod(tTr,trUV(99.9,mu2),0.).rgb*smoothstep(-6.,14.,rm-Rg); } return textureLod(tTr,trUV(h,mu),0.).rgb*smoothstep(-.012,.012,mu-mh); }
vec3 msky(float h,float mu){ return textureLod(tMs,vec2(mu*.5+.5,sqrt(clamp(h/100.,0.,1.)))*(31./32.)+.5/32.,0.).rgb; }
float hg(float c,float g){float d=1.+g*g-2.*g*c;return (1.-g*g)/(4.*PI*d*sqrt(d));}
float phR(float c){return 3./(16.*PI)*(1.+c*c);}
// height of a point t km along a ray that starts at height h with cosine mu, stable in floats
float hAt(float h,float mu,float t){ float r=Rg+h; float q=2.*Rg*h+h*h+2.*r*t*mu+t*t; return q/(sqrt(Rg*Rg+q)+Rg); }
vec2 hitShell(float h,float mu,float R0h){ float r=Rg+h,b=r*mu,c=(h-R0h)*(r+Rg+R0h),d=b*b-c; if(d<0.)return vec2(-1.); d=sqrt(d); return vec2(-b-d,-b+d); }
`;
export const FS_VS = `in vec3 position; void main(){gl_Position=vec4(position.xy,0.,1.);}`;
export const TR_FS = HEAD + ATM + `out vec4 o; void main(){ vec2 uv=(gl_FragCoord.xy-.5)/vec2(255.,63.); float rho=HH*uv.y,r=sqrt(rho*rho+Rg*Rg),a=Rt-r,b=rho+HH,d=a+uv.x*(b-a),mu=d<1e-4?1.:clamp((HH*HH-rho*rho-d*d)/(2.*r*d),-1.,1.); vec3 s=vec3(0); const int N=400; for(int i=0;i<N;i++){ float t=(float(i)+.5)/float(N)*d; float h=sqrt(r*r+t*t+2.*r*mu*t)-Rg; vec3 x;float m;vec3 e;media(h,x,m,e);s+=e;} o=vec4(exp(-s*d/float(N)),1.); }`;
export const MS_FS = HEAD + ATMU + `out vec4 o; void main(){ vec2 uv=(gl_FragCoord.xy-.5)/31.; float mus=uv.x*2.-1.,h=max(uv.y*uv.y*100.,.001); vec3 L=vec3(0),F=vec3(0); vec3 sd=vec3(sqrt(1.-mus*mus),mus,0.); const int Q=8;
for(int a=0;a<Q;a++)for(int b=0;b<Q;b++){ float ph=2.*PI*(float(a)+.5)/float(Q),c=1.-2.*(float(b)+.5)/float(Q),s=sqrt(1.-c*c); vec3 d=vec3(s*cos(ph),c,s*sin(ph)); vec2 g=hitShell(h,c,0.),tp=hitShell(h,c,100.); bool gr=g.x>0.; float tm=gr?g.x:tp.y; vec3 T=vec3(1); const int N=24;
 for(int i=0;i<N;i++){ float dt=tm/float(N),t=(float(i)+.5)*dt,hh=hAt(h,c,t),r=Rg+hh; float ms=(dot(d,sd)*t+(Rg+h)*mus)/r; vec3 R,e;float m;media(hh,R,m,e); vec3 S=R+m; vec3 st=exp(-e*dt); vec3 k=(1.-st)/max(e,1e-7); F+=T*S*k; L+=T*S*k*transm(hh,ms)/(4.*PI); T*=st; }
 if(gr){ float ms=(dot(d,sd)*tm+(Rg+h)*mus)/Rg; L+=T*transm(0.,ms)*sat(ms)*.1/PI; } }
 L/=float(Q*Q); F/=float(Q*Q); o=vec4(L/(1.-min(F,.98)),1.); }`;
