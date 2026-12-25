// Shared GLSL: hashes, noise, sampling helpers.
export const NOISE = /* glsl */`
float h11(float p){ p=fract(p*.1031); p*=p+33.33; p*=p+p; return fract(p); }
float h12(vec2 p){ vec3 p3=fract(vec3(p.xyx)*.1031); p3+=dot(p3,p3.yzx+33.33); return fract((p3.x+p3.y)*p3.z); }
float h13(vec3 p3){ p3=fract(p3*.1031); p3+=dot(p3,p3.zyx+31.32); return fract((p3.x+p3.y)*p3.z); }
vec2 h22(vec2 p){ vec3 p3=fract(vec3(p.xyx)*vec3(.1031,.1030,.0973)); p3+=dot(p3,p3.yzx+33.33); return fract((p3.xx+p3.yz)*p3.zy); }
vec3 h33(vec3 p3){ p3=fract(p3*vec3(.1031,.1030,.0973)); p3+=dot(p3,p3.yxz+33.33); return fract((p3.xxy+p3.yxx)*p3.zyx); }
float vn(vec3 p){ vec3 i=floor(p),f=fract(p); f=f*f*f*(f*(f*6.-15.)+10.);
  return mix(mix(mix(h13(i),h13(i+vec3(1,0,0)),f.x),mix(h13(i+vec3(0,1,0)),h13(i+vec3(1,1,0)),f.x),f.y),
             mix(mix(h13(i+vec3(0,0,1)),h13(i+vec3(1,0,1)),f.x),mix(h13(i+vec3(0,1,1)),h13(i+vec3(1,1,1)),f.x),f.y),f.z); }
float vn2(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f);
  return mix(mix(h12(i),h12(i+vec2(1,0)),f.x),mix(h12(i+vec2(0,1)),h12(i+vec2(1,1)),f.x),f.y); }
const mat3 NR=mat3(0.,.8,.6,-.8,.36,-.48,-.6,-.48,.64);
float fbm(vec3 p){ float a=.5,s=0.; for(int i=0;i<4;i++){ s+=a*vn(p); p=NR*p*2.03+7.1; a*=.5; } return s/.9375; }
float fbm6(vec3 p){ float a=.5,s=0.; for(int i=0;i<6;i++){ s+=a*vn(p); p=NR*p*2.03+7.1; a*=.5; } return s; }
float fbm2(vec2 p){ float a=.5,s=0.; for(int i=0;i<5;i++){ s+=a*vn2(p); p=mat2(.8,.6,-.6,.8)*p*2.03+3.7; a*=.5; } return s; }
vec3 vor(vec3 p){ vec3 i=floor(p),f=fract(p); float a=9.,b=9.,id=0.; for(int x=-1;x<=1;x++)for(int y=-1;y<=1;y++)for(int z=-1;z<=1;z++){
  vec3 g=vec3(x,y,z); vec3 r=g+h33(i+g)-f; float d=dot(r,r); if(d<a){b=a;a=d;id=h13(i+g+3.3);}else if(d<b)b=d; } return vec3(sqrt(a),sqrt(b),id); }
vec3 vor2(vec2 p){ vec2 i=floor(p),f=fract(p); float a=9.,b=9.,id=0.; for(int x=-1;x<=1;x++)for(int y=-1;y<=1;y++){
  vec2 g=vec2(x,y); vec2 r=g+h22(i+g)-f; float d=dot(r,r); if(d<a){b=a;a=d;id=h12(i+g+3.3);}else if(d<b)b=d; } return vec3(sqrt(a),sqrt(b),id); }
float sat(float x){ return clamp(x,0.,1.); }
float lin(float a,float b,float x){ return clamp((x-a)/(b-a),0.,1.); }
mat2 rot(float a){ float c=cos(a),s=sin(a); return mat2(c,-s,s,c); }
`;
export const SAMPLE = /* glsl */`
uniform int uI; uniform int uN;
float ign(vec2 p){ return fract(52.9829189*fract(dot(p,vec2(.06711056,.00583715)))); }
float ph(vec2 p){ vec3 p3=fract(vec3(p.xyx)*.1031); p3+=dot(p3,p3.yzx+33.33); return fract((p3.x+p3.y)*p3.z); }
float r1(int d){ return fract(ph(gl_FragCoord.xy+float(d)*17.13)+float(uI)*.61803398875+float(d)*.137); }
vec2 r2(int d){ vec2 o=vec2(ph(gl_FragCoord.xy+float(d)*31.7),ph(gl_FragCoord.yx+float(d)*47.3+5.5)); return fract(o+float(uI)*vec2(.7548776662,.5698402910)); }
`;
