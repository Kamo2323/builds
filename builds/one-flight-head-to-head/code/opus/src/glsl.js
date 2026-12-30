// Shared shader text. Surfaces write a G-buffer, one pass lights them, water and air follow.
export const NOISE = /* glsl */`
float h11(float p){ p=fract(p*.1031); p*=p+33.33; p*=p+p; return fract(p); }
float h12(vec2 p){ vec3 q=fract(vec3(p.xyx)*.1031); q+=dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
vec2 h22(vec2 p){ vec3 q=fract(vec3(p.xyx)*vec3(.1031,.1030,.0973)); q+=dot(q,q.yzx+33.33); return fract((q.xx+q.yz)*q.zy); }
float h13(vec3 p){ p=fract(p*.1031); p+=dot(p,p.zyx+31.32); return fract((p.x+p.y)*p.z); }
vec3 h33(vec3 p){ p=fract(p*vec3(.1031,.1030,.0973)); p+=dot(p,p.yxz+33.33); return fract((p.xxy+p.yxx)*p.zyx); }
float vn(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(h12(i),h12(i+vec2(1,0)),f.x),mix(h12(i+vec2(0,1)),h12(i+vec2(1,1)),f.x),f.y); }
float vn3(vec3 p){ vec3 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(mix(h13(i),h13(i+vec3(1,0,0)),f.x),mix(h13(i+vec3(0,1,0)),h13(i+vec3(1,1,0)),f.x),f.y),mix(mix(h13(i+vec3(0,0,1)),h13(i+vec3(1,0,1)),f.x),mix(h13(i+vec3(0,1,1)),h13(i+vec3(1,1,1)),f.x),f.y),f.z); }
float fbm(vec2 p){ float a=.5,s=0.; for(int i=0;i<5;i++){ s+=a*vn(p); p=mat2(1.6,1.2,-1.2,1.6)*p+7.1; a*=.5; } return s; }
float fbm3(vec2 p){ float a=.5,s=0.; for(int i=0;i<3;i++){ s+=a*vn(p); p=mat2(1.6,1.2,-1.2,1.6)*p+7.1; a*=.5; } return s; }
float fb3(vec3 p){ float a=.5,s=0.; for(int i=0;i<4;i++){ s+=a*vn3(p); p=p*2.03+vec3(3.1,1.7,5.3); a*=.5; } return s; }
float sat(float x){ return clamp(x,0.,1.); }
vec3 sat3(vec3 x){ return clamp(x,0.,1.); }
float ss(float a,float b,float x){ return smoothstep(a,b,x); }
float lum(vec3 c){ return dot(c,vec3(.2126,.7152,.0722)); }
`;
// photographed skies: a sharp crop of what the lens can see (az -90..90, el -6..61.5) and a small full sphere for light and reflections
export const SKY = /* glsl */`
uniform sampler2DArray tSkyHi,tSkyLo; uniform vec4 uSkyMix; uniform vec3 uSkyMulA,uSkyMulB; uniform vec4 uDisc; uniform vec3 uDiscC; uniform vec2 uSkyRot;
vec3 skyL(vec3 d,float l,float lod,float rot){ float az=atan(d.x,-d.z)+rot*6.2831853,el=asin(clamp(d.y,-1.,1.)); vec3 lo=textureLod(tSkyLo,vec3(az/6.2831853+.5,.5-el/3.14159265,l),lod).rgb; if(lod>1.) return lo;
  vec2 u=vec2(az/3.8397244+.5,(1.0733775-el)/1.1780972); vec2 e=smoothstep(vec2(0.),vec2(.03),u)*smoothstep(vec2(0.),vec2(.03),1.-u); float k=e.x*e.y; if(k>0.) lo=mix(lo,textureLod(tSkyHi,vec3(u,l),0.).rgb,k); return lo; }
vec3 skyAt(vec3 d,float lod){ vec3 a=skyL(d,uSkyMix.x,lod,uSkyRot.x)*uSkyMulA; if(uSkyMix.z>.001) a=mix(a,skyL(d,uSkyMix.y,lod,uSkyRot.y)*uSkyMulB,uSkyMix.z); return a; }
vec3 sunDisc(vec3 d){ float c=dot(d,uDisc.xyz); float a=acos(clamp(c,-1.,1.)); return uDiscC*(smoothstep(.0052,.0040,a)*uDisc.w+.9*exp(-a*46.)+.10*exp(-a*9.)); }
`;
// air: exponential height fog. uFog: density at base, scale height, base height, forward scattering
export const FOG = /* glsl */`
uniform vec4 uFog; uniform vec3 uFogAmb,uFogSun; uniform vec3 uSunC,uSunDir; uniform vec3 uCam;
float fogTau(vec3 ro,vec3 rd,float t){ float k=1./uFog.y; float a=uFog.x*exp(-clamp((ro.y-uFog.z)*k,-3.,30.)); float b=rd.y*k; float x=b*t; return a*(abs(x)<1e-4?t:(1.-exp(-clamp(x,-20.,50.)))/b); }
float hg(float c,float g){ float g2=g*g; return (1.-g2)/(12.566*pow(max(1.+g2-2.*g*c,1e-4),1.5)); }
float phase(float c){ return (hg(c,uFog.w)*.7+hg(c,.12)*.3)*12.566; }
vec3 fogIn(vec3 rd,float vis){ return uFogAmb+uFogSun*vis*phase(dot(rd,uSunDir)); }
`;
export const LIGHTS = /* glsl */`
#define NL 24
uniform vec4 uLP[NL]; uniform vec3 uLC[NL]; uniform int uLN; // position + reach, colour
uniform sampler2D tWarm; uniform vec4 uWarmBox; uniform vec3 uWarm; // light of the town, painted from above
vec3 warmAt(vec3 p){ if(uWarm.x<=0.) return vec3(0.); vec2 u=(p.xz-uWarmBox.xy)/uWarmBox.zw; if(u.x<0.||u.y<0.||u.x>1.||u.y>1.) return vec3(0.); vec2 w=texture(tWarm,u).rg; return uWarm*w.r*exp(-max(p.y-w.g*100.,0.)*.10); }
vec3 lampLight(vec3 p,vec3 n,float wrap){ vec3 s=vec3(0.); for(int i=0;i<uLN;i++){ vec3 q=uLP[i].xyz-p; float d2=dot(q,q); float r=uLP[i].w; float f=max(0.,1.-d2/(r*r)); if(f<=0.) continue; f*=f; float d=sqrt(d2); s+=uLC[i]*f/(d2+(r>300.?900.:.3))*max(wrap,dot(n,q/d)*(1.-wrap)+wrap); } return s; }
`;
export const SHADOW = /* glsl */`
uniform highp sampler2DShadow tSun,tDome; uniform mat4 uSunM[4]; uniform vec4 uSunR[4]; uniform mat4 uDomeM[4]; uniform vec4 uDomeR[4]; uniform vec4 uSunBias;
float shTap(highp sampler2DShadow s,vec3 q,vec4 r,float px){ vec2 u=r.xy+clamp(q.xy,vec2(px*1.5),vec2(1.-px*1.5))*r.zw; float e=px*r.z*.75; return .25*(texture(s,vec3(u+vec2(-e,-e),q.z))+texture(s,vec3(u+vec2(e,-e),q.z))+texture(s,vec3(u+vec2(-e,e),q.z))+texture(s,vec3(u+vec2(e,e),q.z))); }
bool inBox(vec3 q){ return all(greaterThan(q,vec3(.004,.004,0.)))&&all(lessThan(q,vec3(.996,.996,1.))); }
float sunVis(vec3 p,vec3 n){ // helicopter, near, middle, far
  float v=1.; vec3 q=(uSunM[0]*vec4(p+n*.015,1.)).xyz; if(inBox(q)) v=shTap(tSun,q-vec3(0,0,uSunBias.x),uSunR[0],1./2048.);
  q=(uSunM[1]*vec4(p+n*.06,1.)).xyz; if(inBox(q)) return v*shTap(tSun,q-vec3(0,0,uSunBias.y),uSunR[1],1./2048.);
  q=(uSunM[2]*vec4(p+n*.25,1.)).xyz; if(inBox(q)) return v*shTap(tSun,q-vec3(0,0,uSunBias.z),uSunR[2],1./2048.);
  q=(uSunM[3]*vec4(p+n*1.2,1.)).xyz; if(inBox(q)) return v*shTap(tSun,q-vec3(0,0,uSunBias.w),uSunR[3],1./2048.); return v; }
float sunVisFast(vec3 p){ vec3 q=(uSunM[1]*vec4(p,1.)).xyz; if(inBox(q)) return texture(tSun,vec3(uSunR[1].xy+q.xy*uSunR[1].zw,q.z-uSunBias.y)); q=(uSunM[2]*vec4(p,1.)).xyz; if(inBox(q)) return texture(tSun,vec3(uSunR[2].xy+q.xy*uSunR[2].zw,q.z-uSunBias.z)); q=(uSunM[3]*vec4(p,1.)).xyz; if(inBox(q)) return texture(tSun,vec3(uSunR[3].xy+q.xy*uSunR[3].zw,q.z-uSunBias.w)); return 1.; }
float domeVis(int k,vec3 p,vec3 n){ vec3 q; float v=1.; // k picks the direction: maps 0,1 near and wide for direction 0; 2,3 near and wide for direction 1
  q=(uDomeM[k*2]*vec4(p+n*.14,1.)).xyz; if(inBox(q)) return shTap(tDome,q-vec3(0,0,.0014),uDomeR[k*2],1./1536.);
  q=(uDomeM[k*2+1]*vec4(p+n*.6,1.)).xyz; if(inBox(q)) v=shTap(tDome,q-vec3(0,0,.0020),uDomeR[k*2+1],1./1536.); return v; }
`;
export const PACK = /* glsl */`
float eEnc(float e){ return e<=0.?0.:log2(1.+e)/12.; } float eDec(float a){ return exp2(a*12.)-1.; }
`;
export const BRDF = /* glsl */`
float ggx(float nh,float a){ float a2=a*a; float d=nh*nh*(a2-1.)+1.; return a2/(3.14159265*d*d); }
float smithV(float nl,float nv,float a){ float k=a*.5; return .25/((nl*(1.-k)+k)*(nv*(1.-k)+k)); }
vec2 envAB(float nv,float r){ vec4 c0=vec4(-1.,-.0275,-.572,.022),c1=vec4(1.,.0425,1.04,-.04); vec4 q=r*c0+c1; float a=min(q.x*q.x,exp2(-9.28*nv))*q.x+q.y; return vec2(-1.04,1.04)*a+q.zw; }
`;
