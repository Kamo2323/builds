import {T,U} from './base.js'
export const global=/*glsl*/`
uniform float time,summer,fall,cold,night,wet,beam,flash,mirrorPass,shadSize,dust,water;
uniform vec3 sun,solar,dome,mist,autoPos,forward,bloomColor;
uniform mat4 shadowMat,mirrorMat;
uniform sampler2D shade,reflectTex;
#define sat(x) clamp(x,0.,1.)
#define S(a,b,x) smoothstep(a,b,x)
float sq(float x){return x*x;}
vec3 lin(vec3 a){return a*a;}
float hash(vec2 p){
 vec3 p3=fract(vec3(p.xyx)*vec3(.1031,.1030,.0973));
 p3+=dot(p3,p3.yzx+33.33);
 return fract((p3.x+p3.y)*p3.z);
}
float noise(vec2 p){
 vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f);
 return mix(mix(hash(i),hash(i+vec2(1.,0.)),f.x),mix(hash(i+vec2(0.,1.)),hash(i+1.),f.x),f.y);
}
float fb(vec2 p){return noise(p)*.52+noise(p*2.08)*.26+noise(p*4.29)*.135+noise(p*8.46)*.06+noise(p*17.23)*.025;}
float luma(vec3 x){return dot(x,vec3(.2126,.7152,.0722));}
float sunAt(vec3 p){
 vec3 q=(shadowMat*vec4(p,1.)).xyz*.5+.5;
 float e=max(abs(q.x-.5),abs(q.y-.5))*2.;
 if(e>=1.||q.z>1.||q.z<0.)return 1.;
 vec2 f=fract(q.xy*shadSize-.5),uv=(floor(q.xy*shadSize-.5)+.5)/shadSize;
 float z=q.z-.00029;
 vec2 r=vec2(1./shadSize,0.);
 float a=step(z,texture2D(shade,uv).r),b=step(z,texture2D(shade,uv+r.xy).r);
 float c=step(z,texture2D(shade,uv+r.yx).r),d=step(z,texture2D(shade,uv+r.xx).r);
 return mix(mix(mix(a,b,f.x),mix(c,d,f.x),f.y),1.,S(.74,1.,e));
}
vec3 skyLight(vec3 n){
 float hemi=sat(.49+.51*n.y);
 return mix(dome*vec3(.36,.26,.18),dome,hemi);
}
vec3 carspace(vec3 p){
 vec3 v=p-autoPos;
 return vec3(dot(v,vec3(-forward.z,0.,forward.x)),v.y,dot(v,forward));
}
vec3 lamps(vec3 p){
 vec3 a=carspace(p);float d=a.z-1.6;
 float x=(abs(a.x)-.69)/(.5+max(d,0.)*.235);
 float h=(a.y-.63+.047*d)/(.38+max(d,0.)*.11);
 float f=beam*S(0.,1.2,d)*(1.-S(14.,42.,d))*exp(-x*x-.84*h*h);
 return vec3(1.,.79,.52)*f*(.36+1.6/(1.+.017*d*d));
}
vec3 light(vec3 p,vec3 n,float ao){
 float nl=dot(sun,n);
 float sh=sunAt(p+n*.027);
 return skyLight(n)*ao+solar*sh*max(0.,nl)+lamps(p);
}
vec3 air(vec3 rgb,vec3 p){
 vec3 v=p-cameraPosition;float d=length(v);
 float facing=max(0.,dot(v/d,sun));
 float density=mix(.0049,.00098,summer)*(1.-.66*night);
 density*=1.-.56*summer*S(62.,135.,d);float loft=exp(-max(0.,p.y-9.)*.018);
 float amount=1.-exp(-d*density*loft*S(4.,33.,d));
 vec3 haze=mist+solar*(.052*pow(facing,6.)+.18*pow(facing,55.));
 return mix(rgb,haze,amount);
}
vec3 planar(vec3 p,vec2 offset){
 vec4 q=mirrorMat*vec4(p,1.);
 return texture2D(reflectTex,sat(q.xy/q.w*.5+.5+offset)).rgb;
}
`
export const vert=`
attribute vec3 tint;
varying vec3 P,N,C;varying vec2 uv0;
void main(){
 P=(modelMatrix*vec4(position,1.)).xyz;
 N=normalize((vec4(normalMatrix*normal,0.)*viewMatrix).xyz);
 C=tint;uv0=uv;
 gl_Position=projectionMatrix*viewMatrix*vec4(P,1.);
}`
export function shader(body,options={},defs='',vs=vert){
 return new T.ShaderMaterial({uniforms:U,side:T.DoubleSide,vertexShader:vs,fragmentShader:global+`
 varying vec3 P,N,C;varying vec2 uv0;
 `+defs+`
 void main(){
 vec3 n=normalize(N),v=normalize(cameraPosition-P);if(dot(n,v)<0.)n=-n;
 vec2 uv=uv0;
 `+body+`}`,...options})
}
export function plain(body,defs='',options={}){return shader(body+'\n gl_FragColor=vec4(air(rgb,P),1.);',options,defs)}
