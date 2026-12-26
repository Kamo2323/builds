// Shared shader text. Every surface writes a G-buffer, one pass lights it all.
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
`;
export const SKY = /* glsl */`
uniform sampler2DArray tSky; uniform vec4 uSkyMix; uniform vec4 uSkyRot; uniform vec3 uSkyMulA,uSkyMulB; // mix: layerA, layerB, blend, rows/2048
vec3 skyLayer(vec3 d,float layer,float rot,float lod){ float u=atan(d.x,-d.z)/6.2831853+rot; float v=acos(clamp(d.y,-1.,1.))/3.14159265; v=min(v/uSkyMix.w,.998); return textureLod(tSky,vec3(u,v,layer),lod).rgb; }
vec3 skyAt(vec3 d,float lod){ vec3 a=skyLayer(d,uSkyMix.x,uSkyRot.x,lod)*uSkyMulA; if(uSkyMix.z>.001) a=mix(a,skyLayer(d,uSkyMix.y,uSkyRot.y,lod)*uSkyMulB,uSkyMix.z); return a; }
`;
// air: exponential height fog. uFog: density at base, scale height, base height, sun phase g. Colours are the light arriving along the ray.
export const FOG = /* glsl */`
uniform vec4 uFog; uniform vec3 uFogAmb,uFogSun; uniform vec3 uSunC,uSunDir; uniform vec3 uCam; uniform float uFogNear;
float fogTau(vec3 ro,vec3 rd,float t){ float k=1./uFog.y; float a=uFog.x*exp(-clamp((ro.y-uFog.z)*k,-3.,30.)); float b=rd.y*k; float x=b*t; return a*(abs(x)<1e-4?t:(1.-exp(-clamp(x,-20.,50.)))/b); }
float hg(float c,float g){ float g2=g*g; return (1.-g2)/(12.566*pow(max(1.+g2-2.*g*c,1e-4),1.5)); }
vec3 fogIn(vec3 rd,float vis){ float c=dot(rd,uSunDir); return uFogAmb+uFogSun*vis*(hg(c,uFog.w)*.75+hg(c,.1)*.25)*12.566; }
`;
export const LIGHTS = /* glsl */`
#define NL 28
uniform vec4 uLP[NL]; uniform vec3 uLC[NL]; uniform int uLN; // position + radius, colour
uniform mat4 uCarInv; uniform float uHead,uTail,uTailR,uLate; uniform vec3 uTailC;
uniform sampler2D tWarm; uniform vec4 uWarmBox; uniform vec3 uWarm; // town light baked from above
vec3 warmAt(vec3 p){ if(uWarm.x<=0.) return vec3(0.); vec2 u=(p.xz-uWarmBox.xy)/uWarmBox.zw; if(u.x<0.||u.y<0.||u.x>1.||u.y>1.) return vec3(0.); vec2 w=texture(tWarm,u).rg; return uWarm*w.r*exp(-max(p.y-w.g*100.,0.)*.16); }
// lamps of the car, in car space: x forward, y up, z right
vec3 carLights(vec3 wp,vec3 n,float wrap){ if(uHead+uTail<=0.) return vec3(0.); vec3 p=(uCarInv*vec4(wp,1.)).xyz; vec3 nc=mat3(uCarInv)*n; vec3 s=vec3(0.);
  if(uHead>0.&&p.x>2.6) for(int i=-1;i<=1;i+=2){ vec3 q=p-vec3(2.98,.66,float(i)*.56); float d=length(q); vec3 l=q/d; float up=l.y+.012; float side=l.z*float(i);
      float beam=exp(-pow(l.z/.42,2.))*(smoothstep(.012,-.02,up)*exp(up*7.)*1.+.035*exp(-pow(l.y/.25,2.)))*smoothstep(.1,.6,l.x); beam+=2.2*exp(-pow(l.z/.16,2.)-pow((l.y+.035)/.03,2.))*smoothstep(.1,.6,l.x); beam*=mix(1.,smoothstep(.3,6.5,q.x)*(.25+.75*smoothstep(.3,3.5,q.x)),uLate);
      s+=vec3(1.,.84,.62)*uHead*beam/(d*d+1.5)*max(wrap,dot(nc,-l)*(1.-wrap)+wrap); }
  if(uTail>0.&&p.x<.2) for(int i=-1;i<=1;i+=2){ vec3 q=p-vec3(-.93,.62,float(i)*.6); float d=length(q); vec3 l=q/d; s+=uTailC*uTail*uTailR*smoothstep(-.75,.75,-l.x)*smoothstep(.2,-.5,p.x)/(d*d+.30)*max(wrap,dot(nc,-l)*(1.-wrap)+wrap); }
  return s; }
vec3 lampLight(vec3 p,vec3 n,float wrap){ vec3 s=vec3(0.); for(int i=0;i<uLN;i++){ vec3 q=uLP[i].xyz-p; float d2=dot(q,q); float r=uLP[i].w; float f=max(0.,1.-d2/(r*r)); if(f<=0.) continue; f*=f; float d=sqrt(d2); s+=uLC[i]*f/(d2+.4+(r>300.?5.5e4:0.))*max(wrap,dot(n,q/d)*(1.-wrap)+wrap); } return s; }
// closed form glow of a point light in thin air along a ray
vec3 airGlow(vec3 ro,vec3 rd,float t){ vec3 s=vec3(0.); for(int i=0;i<uLN;i++){ vec3 q=ro-uLP[i].xyz; float b=dot(rd,q),c=dot(q,q); float h=sqrt(max(c-b*b,.02)); float g=(atan((t+b)/h)-atan(b/h))/h; if(uLP[i].w<100.) s+=uLC[i]*max(g-3./uLP[i].w,0.); } return s; }
`;
export const SHADOW = /* glsl */`
uniform highp sampler2DShadow tSun,tDome; uniform mat4 uSunM[4]; uniform vec4 uSunR[4]; uniform mat4 uDomeM[4]; uniform vec4 uDomeR[4]; uniform float uSunBias[4];
float shTap(highp sampler2DShadow s,vec3 q,vec4 r,float px){ vec2 u=r.xy+clamp(q.xy,vec2(px),vec2(1.-px))*r.zw; float a=0.; float e=px*r.z*.75; a+=texture(s,vec3(u+vec2(-e,-e),q.z)); a+=texture(s,vec3(u+vec2(e,-e),q.z)); a+=texture(s,vec3(u+vec2(-e,e),q.z)); a+=texture(s,vec3(u+vec2(e,e),q.z)); return a*.25; }
bool inBox(vec3 q){ return all(greaterThan(q,vec3(.004,.004,0.)))&&all(lessThan(q,vec3(.996,.996,1.))); }
float sunVis(vec3 p,vec3 n){ // car map, near map, far map
  float v=1.; vec3 q=(uSunM[0]*vec4(p+n*.012,1.)).xyz; if(inBox(q)) v=shTap(tSun,q-vec3(0,0,uSunBias[0]),uSunR[0],1./1536.);
  q=(uSunM[1]*vec4(p+n*.05,1.)).xyz; if(inBox(q)) return v*shTap(tSun,q-vec3(0,0,uSunBias[1]),uSunR[1],1./2048.);
  q=(uSunM[2]*vec4(p+n*.2,1.)).xyz; if(inBox(q)) return v*shTap(tSun,q-vec3(0,0,uSunBias[2]),uSunR[2],1./2048.); return v; }
float sunVisFar(vec3 p){ vec3 q=(uSunM[1]*vec4(p,1.)).xyz; if(inBox(q)) return texture(tSun,vec3(uSunR[1].xy+q.xy*uSunR[1].zw,q.z-uSunBias[1])); q=(uSunM[2]*vec4(p,1.)).xyz; if(inBox(q)) return texture(tSun,vec3(uSunR[2].xy+q.xy*uSunR[2].zw,q.z-uSunBias[2])); return 1.; }
float otherVis(vec3 p,vec3 n){ vec3 q=(uSunM[3]*vec4(p+n*.2,1.)).xyz; if(inBox(q)) return shTap(tSun,q-vec3(0,0,uSunBias[3]),uSunR[3],1./2048.); return 1.; }
float domeVis(int k,vec3 p,vec3 n){ float v=1.; vec3 q=(uDomeM[k+2]*vec4(p+n*.02,1.)).xyz; if(inBox(q)) v=shTap(tDome,q-vec3(0,0,.002),uDomeR[k+2],1./512.);
  q=(uDomeM[k]*vec4(p+n*.12,1.)).xyz; if(inBox(q)) v*=shTap(tDome,q-vec3(0,0,.0012),uDomeR[k],1./1536.); return v; }
`;
export const PACK = /* glsl */`
float eEnc(float e){ return e<=0.?0.:log2(1.+e)/12.; } float eDec(float a){ return exp2(a*12.)-1.; }
`;
